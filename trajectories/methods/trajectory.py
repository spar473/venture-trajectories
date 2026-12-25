"""Covariate flow model where six-month raising rates depend on seed size and market.

a_{i,j} = exp(alpha_j + x_i @ beta), with smoothness and L2 penalties tuned inside history.
"""

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.optimize import minimize

from ..seeds import Seed
from . import Prediction, local_support_n
from .flow import solve_exact, stretch_matrices

ALL_FEATURES = ("size_rank", "market", "country", "industry")
LAM_DIFF_GRID = (0.5, 2.0, 5.0, 10.0)
LAM_BETA_GRID = (0.5, 1.0, 5.0, 20.0)
DEFAULT_PENALTY = (2.0, 1.0)


def _feature_value(seed: Seed, name: str) -> float:
    if name == "size_rank":
        return 0.0 if seed.size_rank is None else seed.size_rank - 0.5
    if name == "market":
        if seed.market_ratio is None or seed.market_ratio <= 0.0:
            return 0.0
        return float(np.clip(math.log(seed.market_ratio), -1.5, 1.5))
    if name == "country":
        return 0.5 if seed.is_us else -0.5
    if name == "industry":
        return 0.5 if seed.is_software else -0.5
    raise ValueError(f"Unknown feature '{name}'.")


def _design_matrix(seeds: list[Seed], features: tuple[str, ...]) -> np.ndarray:
    if not features:
        return np.zeros((len(seeds), 0), dtype=float)
    return np.array([[_feature_value(s, f) for f in features] for s in seeds], dtype=float)


def _fit_params(
    exposure: np.ndarray,
    events: np.ndarray,
    x_mat: np.ndarray,
    lam_diff: float,
    lam_beta: float,
    init: np.ndarray | None = None,
) -> np.ndarray:
    k = x_mat.shape[1]
    if init is None:
        tot_exp = float(exposure.sum())
        base = math.log(max(float(events.sum()), 0.5) / max(tot_exp, 1.0))
        init = np.concatenate([np.full(4, base), np.zeros(k)])

    def obj_and_grad(params: np.ndarray) -> tuple[float, np.ndarray]:
        alpha = params[:4]
        beta = params[4:]
        lin = (x_mat @ beta) if k > 0 else np.zeros(len(exposure), dtype=float)
        eta = np.clip(alpha[None, :] + lin[:, None], -12.0, 5.0)
        rate = np.exp(eta)
        diff_e = exposure * rate - events
        nll = float(np.sum(exposure * rate - events * eta))
        g_alpha = diff_e.sum(axis=0)
        g_beta = (x_mat.T @ diff_e.sum(axis=1)) if k > 0 else np.zeros(0, dtype=float)

        da = alpha[1:] - alpha[:-1]
        nll += 0.5 * lam_diff * float(np.dot(da, da))
        for j in range(3):
            g_alpha[j] -= lam_diff * da[j]
            g_alpha[j + 1] += lam_diff * da[j]
        if k > 0:
            nll += 0.5 * lam_beta * float(np.dot(beta, beta))
            g_beta += lam_beta * beta
        return nll, np.concatenate([g_alpha, g_beta])

    res = minimize(obj_and_grad, init, jac=True, method="L-BFGS-B")
    return res.x.copy()


def _predict_with_params(
    params: np.ndarray,
    rates_c: np.ndarray,
    x_row: np.ndarray,
    age: float,
) -> float:
    alpha = params[:4]
    beta = params[4:]
    shift = float(np.dot(x_row, beta)) if len(beta) > 0 else 0.0
    rates_a = np.exp(np.clip(alpha + shift, -12.0, 5.0))
    return solve_exact(rates_a, rates_c, start_age=age, end_age=24.0)[1]


def _val_brier(
    params: np.ndarray,
    rates_c: np.ndarray,
    val_seeds: list[Seed],
    features: tuple[str, ...],
    outcome: str,
) -> float:
    x_val = _design_matrix(val_seeds, features)
    errs = []
    for i, seed in enumerate(val_seeds):
        if seed.follow_up_months < 24.0:
            continue
        ev = seed.event_months(outcome)
        if ev is not None and ev <= 0.0:
            continue
        y = float(ev is not None and 0.0 < ev <= 24.0)
        p = _predict_with_params(params, rates_c, x_val[i], 0.0)
        errs.append((p - y) ** 2)
    return float(np.mean(errs)) if errs else float("inf")


def _select_features_and_penalty(
    ordered: list[Seed],
    exposure: np.ndarray,
    event_a: np.ndarray,
    event_c: np.ndarray,
    has_closures: bool,
    outcome: str,
    *,
    allow_industry: bool,
) -> tuple[tuple[str, ...], float, float, tuple[dict[str, Any], ...]]:
    completed_idx = [
        i
        for i, s in enumerate(ordered)
        if s.follow_up_months >= 24.0 and not ((ev := s.event_months(outcome)) is not None and ev <= 0.0)
    ]
    if len(completed_idx) < 80:
        return ("size_rank",), DEFAULT_PENALTY[0], DEFAULT_PENALTY[1], ()
    split = int(len(completed_idx) * 0.6)
    tr_idx, va_idx = completed_idx[:split], completed_idx[split:]
    tr_s = [ordered[i] for i in tr_idx]
    va_s = [ordered[i] for i in va_idx]
    tr_e, tr_a, tr_c = exposure[tr_idx], event_a[tr_idx], event_c[tr_idx]
    tot_e = tr_e.sum(axis=0)
    rates_c = (
        np.where(tot_e > 0, tr_c.sum(axis=0) / np.where(tot_e > 0, tot_e, 1.0), 0.0)
        if has_closures
        else np.zeros(4, dtype=float)
    )
    # Tune stretch smoothness on the base model, then tune covariate shrinkage with size_rank.
    lam_d, best_base = DEFAULT_PENALTY[0], float("inf")
    x0_tr = _design_matrix(tr_s, ())
    for cand_d in LAM_DIFF_GRID:
        p0 = _fit_params(tr_e, tr_a, x0_tr, cand_d, 0.0)
        score = _val_brier(p0, rates_c, va_s, (), outcome)
        if score < best_base:
            best_base, lam_d = score, cand_d

    lam_b = DEFAULT_PENALTY[1]
    if len({_feature_value(s, "size_rank") for s in tr_s}) >= 2:
        x1_tr = _design_matrix(tr_s, ("size_rank",))
        best_b = float("inf")
        for cand_b in LAM_BETA_GRID:
            p1 = _fit_params(tr_e, tr_a, x1_tr, lam_d, cand_b)
            score = _val_brier(p1, rates_c, va_s, ("size_rank",), outcome)
            if score < best_b:
                best_b, lam_b = score, cand_b

    chosen: list[str] = []
    current = best_base
    candidates = ALL_FEATURES if allow_industry else ALL_FEATURES[:-1]
    trace: list[dict[str, Any]] = []
    for feat in candidates:
        vals = {_feature_value(s, feat) for s in tr_s}
        if len(vals) < 2:
            trace.append({"feature": feat, "kept": False, "reason": "constant"})
            continue
        trial_feats = tuple([*chosen, feat])
        params = _fit_params(tr_e, tr_a, _design_matrix(tr_s, trial_feats), lam_d, lam_b)
        score = _val_brier(params, rates_c, va_s, trial_feats, outcome)
        kept = score < current - 1e-5
        trace.append(
            {
                "feature": feat,
                "kept": kept,
                "val_brier_before": round(current, 6),
                "val_brier_after": round(score, 6),
            }
        )
        if kept:
            chosen.append(feat)
            current = score
    return tuple(chosen), lam_d, lam_b, tuple(trace)


@dataclass(frozen=True)
class TrajectoryModel:
    """Covariate piecewise-exponential flow model with bootstrap parameter draws."""

    history: list[Seed]
    features: tuple[str, ...]
    params: np.ndarray
    rates_c: np.ndarray
    draws_params: np.ndarray
    draws_c: np.ndarray
    lam_diff: float
    lam_beta: float
    steps: tuple[dict[str, Any], ...]
    outcome: str = "labelled"

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        """Predict 24-month raising probability and bootstrap 90% range."""
        x_row = np.array([_feature_value(seed, f) for f in self.features], dtype=float)
        rate = _predict_with_params(self.params, self.rates_c, x_row, age)
        if len(self.draws_params) == 0:
            lo = hi = rate
        else:
            reps = [
                _predict_with_params(dp, dc, x_row, age)
                for dp, dc in zip(self.draws_params, self.draws_c, strict=True)
            ]
            lo_v, hi_v = np.percentile(reps, [5.0, 95.0])
            lo, hi = float(min(lo_v, rate)), float(max(hi_v, rate))
        support = local_support_n(seed, self.history, age, self.outcome)
        return Prediction(rate=rate, low=lo, high=hi, group_size=support)


def fit(
    history: list[Seed],
    *,
    outcome: str = "labelled",
    seed: int = 0,
    bootstrap_draws: int = 50,
    features: tuple[str, ...] | None = None,
    lam_diff: float | None = None,
    lam_beta: float | None = None,
    allow_industry: bool = True,
) -> TrajectoryModel:
    """Fit covariate flow model, selecting features and penalties inside history by default."""
    ordered = sorted(history, key=lambda s: s.seed_date)
    exposure, event_a, event_c, has_closures = stretch_matrices(ordered, outcome)
    if features is None or lam_diff is None or lam_beta is None:
        sel_f, sel_d, sel_b, steps = _select_features_and_penalty(
            ordered, exposure, event_a, event_c, has_closures, outcome, allow_industry=allow_industry
        )
        features = sel_f if features is None else features
        lam_diff = sel_d if lam_diff is None else lam_diff
        lam_beta = sel_b if lam_beta is None else lam_beta
    else:
        steps = ()

    tot_e = exposure.sum(axis=0)
    rates_c = (
        np.where(tot_e > 0, event_c.sum(axis=0) / np.where(tot_e > 0, tot_e, 1.0), 0.0)
        if has_closures
        else np.zeros(4, dtype=float)
    )
    x_mat = _design_matrix(ordered, features)
    n = len(ordered)
    if n == 0:
        return TrajectoryModel(
            [],
            features,
            np.zeros(4 + len(features)),
            rates_c,
            np.zeros((0, 4 + len(features))),
            np.zeros((0, 4)),
            lam_diff,
            lam_beta,
            steps,
            outcome,
        )
    params = _fit_params(exposure, event_a, x_mat, lam_diff, lam_beta)
    rng = np.random.default_rng(seed)
    draws_p = np.zeros((bootstrap_draws, len(params)), dtype=float)
    draws_c = np.zeros((bootstrap_draws, 4), dtype=float)
    for b in range(bootstrap_draws):
        idx = rng.integers(0, n, size=n)
        draws_p[b] = _fit_params(exposure[idx], event_a[idx], x_mat[idx], lam_diff, lam_beta, init=params)
        if has_closures:
            exp_b = exposure[idx].sum(axis=0)
            draws_c[b] = np.where(exp_b > 0, event_c[idx].sum(axis=0) / np.where(exp_b > 0, exp_b, 1.0), 0.0)
    return TrajectoryModel(
        history=ordered,
        features=features,
        params=params,
        rates_c=rates_c,
        draws_params=draws_p,
        draws_c=draws_c,
        lam_diff=lam_diff,
        lam_beta=lam_beta,
        steps=steps,
        outcome=outcome,
    )
