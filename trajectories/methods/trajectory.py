"""Covariate flow model where six-month raising rates depend on seed size and market.

a_{i,j} = exp(alpha_j + x_i @ beta), with smoothness and L2 penalties tuned inside history.
"""

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.optimize import minimize

from ..seeds import Seed
from . import Prediction, bootstrap_range, completed_split, local_support_n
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


def _design(seeds: list[Seed], features: tuple[str, ...]) -> np.ndarray:
    if not features:
        return np.zeros((len(seeds), 0), dtype=float)
    return np.array([[_feature_value(s, f) for f in features] for s in seeds], dtype=float)


def _closure_rates(exposure: np.ndarray, event_c: np.ndarray, has_c: bool) -> np.ndarray:
    if not has_c:
        return np.zeros(4, dtype=float)
    tot_e = exposure.sum(axis=0)
    return np.where(tot_e > 0, event_c.sum(axis=0) / np.where(tot_e > 0, tot_e, 1.0), 0.0)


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
        base = math.log(max(float(events.sum()), 0.5) / max(float(exposure.sum()), 1.0))
        init = np.concatenate([np.full(4, base), np.zeros(k)])

    def obj_and_grad(params: np.ndarray) -> tuple[float, np.ndarray]:
        alpha, beta = params[:4], params[4:]
        lin = (x_mat @ beta) if k > 0 else np.zeros(len(exposure), dtype=float)
        eta = np.clip(alpha[None, :] + lin[:, None], -12.0, 5.0)
        rate = np.exp(eta)
        diff_e = exposure * rate - events
        nll = float(np.sum(diff_e + events * (1.0 - eta)))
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

    return minimize(obj_and_grad, init, jac=True, method="L-BFGS-B").x.copy()


def _predict_params(params: np.ndarray, rates_c: np.ndarray, x_row: np.ndarray, age: float) -> float:
    shift = float(np.dot(x_row, params[4:])) if len(params) > 4 else 0.0
    rates_a = np.exp(np.clip(params[:4] + shift, -12.0, 5.0))
    return solve_exact(rates_a, rates_c, start_age=age, end_age=24.0)[1]


def _val_brier(
    params: np.ndarray, rates_c: np.ndarray, val: list[Seed], feats: tuple[str, ...], outcome: str
) -> float:
    x_val = _design(val, feats)
    errs = []
    for i, seed in enumerate(val):
        ev = seed.event_months(outcome)
        if seed.follow_up_months < 24.0 or (ev is not None and ev <= 0.0):
            continue
        y = float(ev is not None and 0.0 < ev <= 24.0)
        errs.append((_predict_params(params, rates_c, x_val[i], 0.0) - y) ** 2)
    return float(np.mean(errs)) if errs else float("inf")


def _tune_penalties(
    tr_s: list[Seed], va_s: list[Seed], tr_e: np.ndarray, tr_a: np.ndarray, rates_c: np.ndarray, outcome: str
) -> tuple[float, float, float]:
    lam_d, best_base = DEFAULT_PENALTY[0], float("inf")
    x0 = _design(tr_s, ())
    for cand_d in LAM_DIFF_GRID:
        score = _val_brier(_fit_params(tr_e, tr_a, x0, cand_d, 0.0), rates_c, va_s, (), outcome)
        if score < best_base:
            best_base, lam_d = score, cand_d
    lam_b = DEFAULT_PENALTY[1]
    if len({_feature_value(s, "size_rank") for s in tr_s}) >= 2:
        x1, best_b = _design(tr_s, ("size_rank",)), float("inf")
        for cand_b in LAM_BETA_GRID:
            p1 = _fit_params(tr_e, tr_a, x1, lam_d, cand_b)
            score = _val_brier(p1, rates_c, va_s, ("size_rank",), outcome)
            if score < best_b:
                best_b, lam_b = score, cand_b
    return lam_d, lam_b, best_base


def _select_features(
    ordered: list[Seed],
    exposure: np.ndarray,
    event_a: np.ndarray,
    event_c: np.ndarray,
    has_c: bool,
    outcome: str,
    *,
    allow_industry: bool,
) -> tuple[tuple[str, ...], float, float, tuple[dict[str, Any], ...]]:
    tr_i, va_i = completed_split(ordered, outcome)
    if not tr_i:
        return ("size_rank",), DEFAULT_PENALTY[0], DEFAULT_PENALTY[1], ()
    tr_s, va_s = [ordered[i] for i in tr_i], [ordered[i] for i in va_i]
    tr_e, tr_a = exposure[tr_i], event_a[tr_i]
    rates_c = _closure_rates(tr_e, event_c[tr_i], has_c)
    lam_d, lam_b, current = _tune_penalties(tr_s, va_s, tr_e, tr_a, rates_c, outcome)
    chosen: list[str] = []
    trace: list[dict[str, Any]] = []
    for feat in ALL_FEATURES if allow_industry else ALL_FEATURES[:-1]:
        if len({_feature_value(s, feat) for s in tr_s}) < 2:
            trace.append({"feature": feat, "kept": False, "reason": "constant"})
            continue
        trial = (*chosen, feat)
        score = _val_brier(
            _fit_params(tr_e, tr_a, _design(tr_s, trial), lam_d, lam_b), rates_c, va_s, trial, outcome
        )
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
        rate = _predict_params(self.params, self.rates_c, x_row, age)
        reps = [
            _predict_params(dp, dc, x_row, age)
            for dp, dc in zip(self.draws_params, self.draws_c, strict=True)
        ]
        lo, hi = bootstrap_range(rate, reps)
        return Prediction(
            rate=rate, low=lo, high=hi, group_size=local_support_n(seed, self.history, age, self.outcome)
        )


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
    exp, ev_a, ev_c, has_c = stretch_matrices(ordered, outcome)
    steps: tuple[dict[str, Any], ...] = ()
    if features is None or lam_diff is None or lam_beta is None:
        sel_f, sel_d, sel_b, steps = _select_features(
            ordered, exp, ev_a, ev_c, has_c, outcome, allow_industry=allow_industry
        )
        features = sel_f if features is None else features
        lam_diff = sel_d if lam_diff is None else lam_diff
        lam_beta = sel_b if lam_beta is None else lam_beta
    rates_c = _closure_rates(exp, ev_c, has_c)
    x_mat, n = _design(ordered, features), len(ordered)
    params = _fit_params(exp, ev_a, x_mat, lam_diff, lam_beta) if n else np.zeros(4 + len(features))
    rng, n_draws = np.random.default_rng(seed), bootstrap_draws if n else 0
    draws_p = np.zeros((n_draws, len(params)), dtype=float)
    draws_c = np.zeros((n_draws, 4), dtype=float)
    for b in range(n_draws):
        idx = rng.integers(0, n, size=n)
        draws_p[b] = _fit_params(exp[idx], ev_a[idx], x_mat[idx], lam_diff, lam_beta, init=params)
        draws_c[b] = _closure_rates(exp[idx], ev_c[idx], has_c)
    return TrajectoryModel(
        ordered, features, params, rates_c, draws_p, draws_c, lam_diff, lam_beta, steps, outcome
    )
