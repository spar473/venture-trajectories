"""Plain average baseline: raising rate for all completed past seeds still at risk."""

from dataclasses import dataclass

from ..seeds import Seed
from . import Prediction, at_risk_completed, did_raise_by_horizon, jeffreys_interval


@dataclass(frozen=True)
class AverageModel:
    """Stores past history so age-conditioned rates can be computed at predict time."""

    history: list[Seed]
    outcome: str = "labelled"

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        """Return the overall rate and 90% Jeffreys interval among at-risk peers."""
        peers = at_risk_completed(self.history, age, self.outcome)
        total = len(peers)
        if total == 0:
            return Prediction(rate=0.0, low=0.0, high=1.0, group_size=0.0)
        hits = sum(did_raise_by_horizon(p, age, self.outcome) for p in peers)
        lo, hi = jeffreys_interval(hits, total)
        return Prediction(rate=hits / total, low=lo, high=hi, group_size=float(total))


def fit(history: list[Seed], *, outcome: str = "labelled", seed: int = 0) -> AverageModel:
    """Fit the plain average baseline on a strictly past history."""
    del seed
    return AverageModel(history=list(history), outcome=outcome)
