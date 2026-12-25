"""Shared prediction types and small helpers used across all forecasting methods."""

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

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        """Predict the 24-month raising rate for a seed still without an event at age."""
        ...


def is_at_risk(seed: Seed, age: float, outcome: str) -> bool:
    """True when the seed had neither raised nor closed on or before age."""
    event = seed.event_months(outcome)
    if event is not None and event <= age:
        return False
    return not (seed.closed_months is not None and seed.closed_months <= age)


def did_raise_by_horizon(seed: Seed, age: float, outcome: str, horizon: float = HORIZON_MONTHS) -> bool:
    """True when the target event happened strictly after age and within horizon."""
    event = seed.event_months(outcome)
    return event is not None and age < event <= horizon


def at_risk_completed(
    history: list[Seed], age: float, outcome: str, horizon: float = HORIZON_MONTHS
) -> list[Seed]:
    """Completed past seeds (follow_up >= horizon) still at risk at age."""
    return [s for s in history if s.follow_up_months >= horizon and is_at_risk(s, age, outcome)]


def jeffreys_interval(successes: float, total: float) -> tuple[float, float]:
    """5th and 95th percentiles of Beta(successes + 0.5, total - successes + 0.5)."""
    a = max(successes + 0.5, 1e-6)
    b = max(total - successes + 0.5, 1e-6)
    lo, hi = beta.ppf([0.05, 0.95], a, b)
    return float(lo), float(hi)


def beta_interval(alpha_param: float, beta_param: float) -> tuple[float, float]:
    """5th and 95th percentiles of Beta(alpha_param, beta_param)."""
    lo, hi = beta.ppf([0.05, 0.95], max(alpha_param, 1e-6), max(beta_param, 1e-6))
    return float(lo), float(hi)


def kish_n(weights: np.ndarray) -> float:
    """Effective group size (sum w)^2 / sum(w^2)."""
    total = float(weights.sum())
    if total <= 0.0:
        return 0.0
    denom = float(np.sum(weights * weights))
    return (total * total) / denom if denom > 0.0 else 0.0


def local_support_n(
    seed: Seed,
    history: list[Seed],
    age: float,
    outcome: str,
    bandwidth: float = 0.20,
) -> float:
    """Gaussian-weighted effective count of completed at-risk peers near seed's size rank."""
    peers = at_risk_completed(history, age, outcome)
    if seed.size_rank is None:
        return float(len(peers))
    ranks = np.array([p.size_rank for p in peers if p.size_rank is not None], dtype=float)
    if len(ranks) == 0:
        return 0.0
    weights = np.exp(-0.5 * ((ranks - seed.size_rank) / bandwidth) ** 2)
    return kish_n(weights)
