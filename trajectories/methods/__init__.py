"""Shared prediction types and small helpers used across all forecasting methods."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

import numpy as np
from scipy.stats import beta

from ..seeds import Seed

HORIZON_MONTHS = 24.0


@dataclass(frozen=True)
class Prediction:
    """Rate, 90% interval and effective group size for one seed at a given age."""

    rate: float
    low: float
    high: float
    group_size: float


class FittedMethod(Protocol):
    """A method already fitted on a strictly past history."""

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction: ...


def is_at_risk(seed: Seed, age: float, outcome: str) -> bool:
    """True when the seed had neither raised nor closed on or before age."""
    event = seed.event_months(outcome)
    return not (
        (event is not None and event <= age) or (seed.closed_months is not None and seed.closed_months <= age)
    )


def did_raise_by_horizon(seed: Seed, age: float, outcome: str, horizon: float = HORIZON_MONTHS) -> bool:
    """True when the target event happened strictly after age and within horizon."""
    event = seed.event_months(outcome)
    return event is not None and age < event <= horizon


def at_risk_completed(
    history: list[Seed], age: float, outcome: str, horizon: float = HORIZON_MONTHS
) -> list[Seed]:
    """Completed past seeds (follow_up >= horizon) still at risk at age."""
    return [s for s in history if s.follow_up_months >= horizon and is_at_risk(s, age, outcome)]


def beta_interval(alpha_param: float, beta_param: float) -> tuple[float, float]:
    """5th and 95th percentiles of Beta(alpha_param, beta_param)."""
    lo, hi = beta.ppf([0.05, 0.95], max(alpha_param, 1e-6), max(beta_param, 1e-6))
    return float(lo), float(hi)


def jeffreys_interval(successes: float, total: float) -> tuple[float, float]:
    """5th and 95th percentiles of Beta(successes + 0.5, total - successes + 0.5)."""
    return beta_interval(successes + 0.5, total - successes + 0.5)


def kish_n(weights: np.ndarray) -> float:
    """Effective group size (sum w)^2 / sum(w^2)."""
    total, denom = float(weights.sum()), float(np.sum(weights * weights))
    return (total * total) / denom if total > 0.0 and denom > 0.0 else 0.0


def local_support_n(
    seed: Seed, history: list[Seed], age: float, outcome: str, bandwidth: float = 0.20
) -> float:
    """Gaussian-weighted effective count of completed at-risk peers near seed's size rank."""
    peers = at_risk_completed(history, age, outcome)
    if seed.size_rank is None:
        return float(len(peers))
    ranks = np.array([p.size_rank for p in peers if p.size_rank is not None], dtype=float)
    return kish_n(np.exp(-0.5 * ((ranks - seed.size_rank) / bandwidth) ** 2)) if len(ranks) else 0.0


def bootstrap_range(rate: float, reps: list[float]) -> tuple[float, float]:
    """Return 5th-95th percentile range anchored around rate."""
    if not reps:
        return rate, rate
    lo_v, hi_v = np.percentile(reps, [5.0, 95.0])
    return float(min(lo_v, rate)), float(max(hi_v, rate))


def completed_split(
    ordered: list[Seed], outcome: str, active: np.ndarray | None = None
) -> tuple[list[int], list[int]]:
    """Chronological 60/40 index split of completed at-risk seeds, or ([], []) if < 80."""
    done = [
        i
        for i, s in enumerate(ordered)
        if (active is None or active[i])
        and s.follow_up_months >= HORIZON_MONTHS
        and not ((ev := s.event_months(outcome)) is not None and ev <= 0.0)
    ]
    if len(done) < 80:
        return [], []
    cut = int(len(done) * 0.6)
    return done[:cut], done[cut:]


def make_fitters(
    *, allow_industry: bool = True, draws: int = 25
) -> dict[str, Callable[[list[Seed], str, int], FittedMethod]]:
    """Return the six method fitters keyed by method id."""
    from . import average, flow, monthly, size_band, trajectory, weighted

    return {
        "average": lambda h, o, s: average.fit(h, outcome=o, seed=s),
        "size_band": lambda h, o, s: size_band.fit(h, outcome=o, seed=s),
        "weighted": lambda h, o, s: weighted.fit(h, outcome=o, seed=s),
        "monthly": lambda h, o, s: monthly.fit(h, outcome=o, seed=s, bootstrap_draws=draws),
        "flow": lambda h, o, s: flow.fit(h, outcome=o, seed=s, bootstrap_draws=draws),
        "trajectory": lambda h, o, s: trajectory.fit(
            h, outcome=o, seed=s, bootstrap_draws=draws, allow_industry=allow_industry
        ),
    }
