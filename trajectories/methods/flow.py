"""Competing-risks flow model with piecewise-constant rates over four six-month stretches."""

import math
from dataclasses import dataclass

import numpy as np

from ..seeds import Seed
from . import Prediction, at_risk_completed, bootstrap_range

STRETCHES = ((0.0, 6.0), (6.0, 12.0), (12.0, 18.0), (18.0, 24.0))


def solve_exact(
    rates_a: np.ndarray | list[float],
    rates_c: np.ndarray | list[float],
    start_age: float = 0.0,
    end_age: float = 24.0,
) -> tuple[float, float, float]:
    """Exact solution (S, A, C) starting from (1, 0, 0) at start_age."""
    s_val, a_val, c_val = 1.0, 0.0, 0.0
    for (lo, hi), ra, rc in zip(STRETCHES, rates_a, rates_c, strict=True):
        dt = min(hi, end_age) - max(lo, start_age)
        a, c = max(0.0, float(ra)), max(0.0, float(rc))
        if dt <= 0.0 or a + c == 0.0:
            continue
        drained = s_val * (1.0 - math.exp(-(a + c) * dt))
        a_val += drained * (a / (a + c))
        c_val += drained * (c / (a + c))
        s_val -= drained
    return s_val, a_val, c_val


def solve_rk4(
    rates_a: np.ndarray | list[float],
    rates_c: np.ndarray | list[float],
    start_age: float = 0.0,
    end_age: float = 24.0,
    *,
    steps_per_stretch: int = 60,
    trace: list[tuple[float, float, float]] | None = None,
) -> tuple[float, float, float]:
    """Fourth-order Runge-Kutta solution (S, A, C) starting from (1, 0, 0) at start_age."""
    s_val, a_val, c_val = 1.0, 0.0, 0.0
    if trace is not None:
        trace.append((s_val, a_val, c_val))
    for (lo, hi), ra, rc in zip(STRETCHES, rates_a, rates_c, strict=True):
        t0, t1 = max(lo, start_age), min(hi, end_age)
        if t1 <= t0:
            continue
        a, c = max(0.0, float(ra)), max(0.0, float(rc))
        total, h = a + c, (t1 - t0) / steps_per_stretch
        for _ in range(steps_per_stretch):
            k1 = -total * s_val
            k2 = -total * (s_val + 0.5 * h * k1)
            k3 = -total * (s_val + 0.5 * h * k2)
            k4 = -total * (s_val + h * k3)
            ds = (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
            s_val += ds
            if total > 0.0:
                a_val -= ds * (a / total)
                c_val -= ds * (c / total)
            if trace is not None:
                trace.append((s_val, a_val, c_val))
    return s_val, a_val, c_val


def stretch_matrices(history: list[Seed], outcome: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, bool]:
    """Return per-seed (exposure, event_a, event_c) matrices of shape (n, 4) and has_closures."""
    n = len(history)
    exposure, event_a, event_c = np.zeros((n, 4)), np.zeros((n, 4)), np.zeros((n, 4))
    has_closures = False
    for i, seed in enumerate(history):
        ev, cl = seed.event_months(outcome), seed.closed_months
        if ev is not None and ev <= 0.0:
            continue
        end, kind = min(24.0, seed.follow_up_months), ""
        if ev is not None and ev <= end:
            end, kind = ev, "a"
        if cl is not None and 0.0 < cl <= end and (kind != "a" or cl < end):
            end, kind, has_closures = cl, "c", True
        for j, (lo, hi) in enumerate(STRETCHES):
            if end <= lo:
                break
            exposure[i, j] = min(end, hi) - lo
            if kind and lo < end <= hi:
                (event_a if kind == "a" else event_c)[i, j] = 1.0
                break
    return exposure, event_a, event_c, has_closures


def _mle(exp: np.ndarray, ev: np.ndarray) -> np.ndarray:
    return np.where(exp > 0.0, ev / np.where(exp > 0.0, exp, 1.0), 0.0)


@dataclass(frozen=True)
class FlowModel:
    """Piecewise-constant competing-risks rates with company-resampled draws."""

    rates_a: np.ndarray
    rates_c: np.ndarray
    draws_a: np.ndarray
    draws_c: np.ndarray
    n_by_stretch: tuple[float, ...]

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        """Predict 24-month raising probability from age using the exact ODE solution."""
        del seed
        prob = solve_exact(self.rates_a, self.rates_c, start_age=age, end_age=24.0)[1]
        reps = [solve_exact(ra, rc, age, 24.0)[1] for ra, rc in zip(self.draws_a, self.draws_c, strict=True)]
        lo, hi = bootstrap_range(prob, reps)
        return Prediction(
            rate=prob, low=lo, high=hi, group_size=self.n_by_stretch[min(3, max(0, int(age // 6.0)))]
        )


def fit(
    history: list[Seed], *, outcome: str = "labelled", seed: int = 0, bootstrap_draws: int = 100
) -> FlowModel:
    """Fit piecewise-constant raising and closure rates by exact exposure MLE."""
    exp, ev_a, ev_c, has_c = stretch_matrices(history, outcome)
    rates_a = _mle(exp.sum(axis=0), ev_a.sum(axis=0))
    rates_c = _mle(exp.sum(axis=0), ev_c.sum(axis=0)) if has_c else np.zeros(4)
    n, rng = len(history), np.random.default_rng(seed)
    draws_a = np.zeros((bootstrap_draws if n > 0 else 0, 4))
    draws_c = np.zeros((bootstrap_draws if n > 0 else 0, 4))
    for b in range(bootstrap_draws if n > 0 else 0):
        idx = rng.integers(0, n, size=n)
        exp_b = exp[idx].sum(axis=0)
        draws_a[b] = _mle(exp_b, ev_a[idx].sum(axis=0))
        if has_c:
            draws_c[b] = _mle(exp_b, ev_c[idx].sum(axis=0))
    counts = tuple(float(len(at_risk_completed(history, j * 6.0, outcome))) for j in range(4))
    return FlowModel(rates_a, rates_c, draws_a, draws_c, counts)
