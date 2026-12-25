"""Month-by-month discrete-time logistic model using exact grouped binomial likelihood."""

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

from ..seeds import Seed
from . import Prediction, local_support_n

C_GRID = (0.1, 0.5, 2.0, 10.0)
DEFAULT_C = 1.0
HORIZON = 24


def _grouped_arrays(
    history: list[Seed], outcome: str
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, bool]:
    """Return per-company integer months at risk (n,4), event flags (n,4), ranks and closure flag."""
    n = len(history)
    exp_m = np.zeros((n, 4), dtype=float)
    ev_a = np.zeros((n, 4), dtype=float)
    ev_c = np.zeros((n, 4), dtype=float)
    ranks = np.array([0.5 if s.size_rank is None else s.size_rank for s in history], dtype=float) - 0.5
    has_closures = False
    for i, seed in enumerate(history):
        ev, cl = seed.event_months(outcome), seed.closed_months
        if ev is not None and ev <= 0.0:
            continue
        end = min(HORIZON, int(math.floor(seed.follow_up_months)))
        kind = ""
        if ev is not None and ev <= HORIZON and ev <= seed.follow_up_months:
            end, kind = max(1, min(HORIZON, int(math.ceil(ev)))), "a"
        if cl is not None and 0.0 < cl <= HORIZON and cl <= seed.follow_up_months:
            cl_bin = max(1, min(HORIZON, int(math.ceil(cl))))
            if kind != "a" or cl < ev:  # type: ignore[operator]
                end, kind = cl_bin, "c"
                has_closures = True
        for j in range(4):
            lo, hi = j * 6, (j + 1) * 6
            if end <= lo:
                break
            exp_m[i, j] = float(min(end, hi) - lo)
            if kind and lo < end <= hi:
                (ev_a if kind == "a" else ev_c)[i, j] = 1.0
                break
    active = exp_m.sum(axis=1) > 0
    return exp_m, ev_a, ev_c, ranks, active, has_closures


def _fit_coef(exp_m: np.ndarray, ev: np.ndarray, ranks: np.ndarray, c_val: float) -> np.ndarray | None:
    """Fit discrete-time logistic hazard, penalising only the size-rank slope."""
    total_exp, total_ev = float(exp_m.sum()), float(ev.sum())
    if total_exp <= 0.0 or total_ev <= 0.0 or total_ev >= total_exp:
        return None
    base_p = float(np.clip(total_ev / total_exp, 1e-5, 1.0 - 1e-5))
    init = np.array([math.log(base_p / (1.0 - base_p))] * 4 + [0.0], dtype=float)
    lam = 1.0 / c_val

    def obj_and_grad(w: np.ndarray) -> tuple[float, np.ndarray]:
        eta = np.clip(w[:4][None, :] + (ranks * w[4])[:, None], -20.0, 20.0)
        sig = 1.0 / (1.0 + np.exp(-eta))
        nll = float(np.sum(exp_m * np.logaddexp(0.0, eta) - ev * eta))
        reg = 0.5 * 1e-4 * float(np.dot(w[:4], w[:4])) + 0.5 * lam * float(w[4] * w[4])
        diff = exp_m * sig - ev
        g_alpha = diff.sum(axis=0) + 1e-4 * w[:4]
        g_beta = float(np.dot(ranks, diff.sum(axis=1))) + lam * w[4]
        return nll + reg, np.append(g_alpha, g_beta)

    return minimize(obj_and_grad, init, jac=True, method="L-BFGS-B").x.copy()


def _predict_prob(coef_a: np.ndarray | None, coef_c: np.ndarray | None, rank: float, age: float) -> float:
    start = int(math.floor(age)) + 1
    if coef_a is None or start > HORIZON:
        return 0.0
    stretches = (np.arange(start, HORIZON + 1) - 1) // 6
    rc = rank - 0.5
    ha = 1.0 / (1.0 + np.exp(-np.clip(coef_a[stretches] + coef_a[4] * rc, -20.0, 20.0)))
    hc = (
        np.zeros_like(ha)
        if coef_c is None
        else 1.0 / (1.0 + np.exp(-np.clip(coef_c[stretches] + coef_c[4] * rc, -20.0, 20.0)))
    )
    surv, total = 1.0, 0.0
    for a_i, c_i in zip(ha, hc, strict=True):
        step = float(a_i + c_i)
        total += surv * float(a_i) * (1.0 if step <= 1.0 else 1.0 / step)
        surv *= max(0.0, 1.0 - min(1.0, step))
    return float(min(1.0, max(0.0, total)))


def _tune_c(
    ordered: list[Seed],
    exp_m: np.ndarray,
    ev_a: np.ndarray,
    ev_c: np.ndarray,
    ranks: np.ndarray,
    active: np.ndarray,
    has_c: bool,
    outcome: str,
) -> float:
    done = [
        i
        for i, s in enumerate(ordered)
        if active[i]
        and s.follow_up_months >= HORIZON
        and not ((ev := s.event_months(outcome)) is not None and ev <= 0.0)
    ]
    if len(done) < 80:
        return DEFAULT_C
    split = int(len(done) * 0.6)
    tr, va = np.array(done[:split], dtype=int), np.array(done[split:], dtype=int)
    va_y = (ev_a[va].sum(axis=1) > 0).astype(float)
    best_c, best_err = DEFAULT_C, float("inf")
    for c_val in C_GRID:
        ca = _fit_coef(exp_m[tr], ev_a[tr], ranks[tr], c_val)
        cc = _fit_coef(exp_m[tr], ev_c[tr], ranks[tr], c_val) if has_c else None
        preds = np.array([_predict_prob(ca, cc, float(ranks[i] + 0.5), 0.0) for i in va], dtype=float)
        err = float(np.mean((preds - va_y) ** 2))
        if err < best_err:
            best_err, best_c = err, c_val
    return best_c


@dataclass(frozen=True)
class MonthlyModel:
    """Discrete-time logistic hazards with company-resampled parameter draws."""

    history: list[Seed]
    coef_a: np.ndarray | None
    coef_c: np.ndarray | None
    draws_a: tuple[np.ndarray | None, ...]
    draws_c: tuple[np.ndarray | None, ...]
    c_val: float
    outcome: str = "labelled"

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        """Predict cumulative 24-month probability and bootstrap 90% range."""
        rank = 0.5 if seed.size_rank is None else seed.size_rank
        rate = _predict_prob(self.coef_a, self.coef_c, rank, age)
        if not self.draws_a:
            lo = hi = rate
        else:
            reps = [
                _predict_prob(ca, cc, rank, age) for ca, cc in zip(self.draws_a, self.draws_c, strict=True)
            ]
            lo_v, hi_v = np.percentile(reps, [5.0, 95.0])
            lo, hi = float(min(lo_v, rate)), float(max(hi_v, rate))
        return Prediction(
            rate=rate, low=lo, high=hi, group_size=local_support_n(seed, self.history, age, self.outcome)
        )


def fit(
    history: list[Seed], *, outcome: str = "labelled", seed: int = 0, bootstrap_draws: int = 50
) -> MonthlyModel:
    """Fit discrete-time logistic model with inner-tuned slope penalty and company bootstrap."""
    ordered = sorted(history, key=lambda s: s.seed_date)
    exp_m, ev_a, ev_c, ranks, active, has_c = _grouped_arrays(ordered, outcome)
    c_val = _tune_c(ordered, exp_m, ev_a, ev_c, ranks, active, has_c, outcome)
    idx_all = np.flatnonzero(active)
    coef_a = _fit_coef(exp_m[idx_all], ev_a[idx_all], ranks[idx_all], c_val)
    coef_c = _fit_coef(exp_m[idx_all], ev_c[idx_all], ranks[idx_all], c_val) if has_c else None
    rng = np.random.default_rng(seed)
    draws_a, draws_c = [], []
    if bootstrap_draws > 0 and len(idx_all) > 0:
        for _ in range(bootstrap_draws):
            s_idx = rng.choice(idx_all, size=len(idx_all), replace=True)
            draws_a.append(_fit_coef(exp_m[s_idx], ev_a[s_idx], ranks[s_idx], c_val))
            draws_c.append(_fit_coef(exp_m[s_idx], ev_c[s_idx], ranks[s_idx], c_val) if has_c else None)
    return MonthlyModel(ordered, coef_a, coef_c, tuple(draws_a), tuple(draws_c), c_val, outcome)
