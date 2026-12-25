"""Month-by-month discrete-time logistic model using exact grouped binomial likelihood."""

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

from ..seeds import Seed
from . import Prediction, bootstrap_range, completed_split, local_support_n

C_GRID = (0.1, 0.5, 2.0, 10.0)
DEFAULT_C = 1.0
HORIZON = 24


def _grouped_arrays(
    history: list[Seed], outcome: str
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, bool]:
    """Return per-company integer months at risk (n,4), event flags (n,4), ranks and closure flag."""
    n = len(history)
    exp_m, ev_a, ev_c = np.zeros((n, 4)), np.zeros((n, 4)), np.zeros((n, 4))
    ranks = np.array([0.5 if s.size_rank is None else s.size_rank for s in history]) - 0.5
    has_c = False
    for i, seed in enumerate(history):
        ev, cl = seed.event_months(outcome), seed.closed_months
        if ev is not None and ev <= 0.0:
            continue
        end, kind = min(HORIZON, int(math.floor(seed.follow_up_months))), ""
        if ev is not None and ev <= HORIZON and ev <= seed.follow_up_months:
            end, kind = max(1, min(HORIZON, int(math.ceil(ev)))), "a"
        if (
            cl is not None
            and 0.0 < cl <= HORIZON
            and cl <= seed.follow_up_months
            and (kind != "a" or cl < ev)
        ):  # type: ignore[operator]
            end, kind, has_c = max(1, min(HORIZON, int(math.ceil(cl)))), "c", True
        for j in range(4):
            if end <= j * 6:
                break
            exp_m[i, j] = float(min(end, (j + 1) * 6) - j * 6)
            if kind and j * 6 < end <= (j + 1) * 6:
                (ev_a if kind == "a" else ev_c)[i, j] = 1.0
                break
    return exp_m, ev_a, ev_c, ranks, exp_m.sum(axis=1) > 0, has_c


def _fit_coef(exp_m: np.ndarray, ev: np.ndarray, ranks: np.ndarray, c_val: float) -> np.ndarray | None:
    """Fit discrete-time logistic hazard, penalising only the size-rank slope."""
    tot_exp, tot_ev = float(exp_m.sum()), float(ev.sum())
    if tot_exp <= 0.0 or tot_ev <= 0.0 or tot_ev >= tot_exp:
        return None
    base_p = float(np.clip(tot_ev / tot_exp, 1e-5, 1.0 - 1e-5))
    init, lam = np.array([math.log(base_p / (1.0 - base_p))] * 4 + [0.0]), 1.0 / c_val

    def obj_and_grad(w: np.ndarray) -> tuple[float, np.ndarray]:
        eta = np.clip(w[:4][None, :] + (ranks * w[4])[:, None], -20.0, 20.0)
        nll = float(np.sum(exp_m * np.logaddexp(0.0, eta) - ev * eta))
        reg = 0.5 * 1e-4 * float(np.dot(w[:4], w[:4])) + 0.5 * lam * float(w[4] * w[4])
        diff = exp_m / (1.0 + np.exp(-eta)) - ev
        return nll + reg, np.append(
            diff.sum(axis=0) + 1e-4 * w[:4], float(np.dot(ranks, diff.sum(axis=1))) + lam * w[4]
        )

    return minimize(obj_and_grad, init, jac=True, method="L-BFGS-B").x.copy()


def _predict_prob(ca: np.ndarray | None, cc: np.ndarray | None, rank: float, age: float) -> float:
    start = int(math.floor(age)) + 1
    if ca is None or start > HORIZON:
        return 0.0
    st, rc = (np.arange(start, HORIZON + 1) - 1) // 6, rank - 0.5
    ha = 1.0 / (1.0 + np.exp(-np.clip(ca[st] + ca[4] * rc, -20.0, 20.0)))
    hc = np.zeros_like(ha) if cc is None else 1.0 / (1.0 + np.exp(-np.clip(cc[st] + cc[4] * rc, -20.0, 20.0)))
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
    tr_i, va_i = completed_split(ordered, outcome, active)
    if not tr_i:
        return DEFAULT_C
    tr, va = np.array(tr_i, int), np.array(va_i, int)
    va_y, best_c, best_err = (ev_a[va].sum(axis=1) > 0).astype(float), DEFAULT_C, float("inf")
    for c_val in C_GRID:
        ca = _fit_coef(exp_m[tr], ev_a[tr], ranks[tr], c_val)
        cc = _fit_coef(exp_m[tr], ev_c[tr], ranks[tr], c_val) if has_c else None
        err = float(
            np.mean((np.array([_predict_prob(ca, cc, float(ranks[i] + 0.5), 0.0) for i in va]) - va_y) ** 2)
        )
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
        reps = [_predict_prob(ca, cc, rank, age) for ca, cc in zip(self.draws_a, self.draws_c, strict=True)]
        lo, hi = bootstrap_range(rate, reps)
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
    idx_all, rng = np.flatnonzero(active), np.random.default_rng(seed)
    coef_a = _fit_coef(exp_m[idx_all], ev_a[idx_all], ranks[idx_all], c_val)
    coef_c = _fit_coef(exp_m[idx_all], ev_c[idx_all], ranks[idx_all], c_val) if has_c else None
    draws_a, draws_c = [], []
    for _ in range(bootstrap_draws if len(idx_all) > 0 else 0):
        s_idx = rng.choice(idx_all, size=len(idx_all), replace=True)
        draws_a.append(_fit_coef(exp_m[s_idx], ev_a[s_idx], ranks[s_idx], c_val))
        draws_c.append(_fit_coef(exp_m[s_idx], ev_c[s_idx], ranks[s_idx], c_val) if has_c else None)
    return MonthlyModel(ordered, coef_a, coef_c, tuple(draws_a), tuple(draws_c), c_val, outcome)
