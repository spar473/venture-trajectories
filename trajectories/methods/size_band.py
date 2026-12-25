"""Size-band method: rate for completed past seeds between half and double the seed size."""

import math
from dataclasses import dataclass

from ..seeds import Seed
from . import Prediction, at_risk_completed, did_raise_by_horizon, jeffreys_interval

MIN_BAND_SIZE = 5
LOG_TWO = math.log(2.0)


@dataclass(frozen=True)
class SizeBandModel:
    """Matches completed at-risk peers whose seed amount is within 0.5x to 2.0x."""

    history: list[Seed]
    outcome: str = "labelled"

    def predict(self, seed: Seed, age: float = 0.0) -> Prediction:
        """Return the band rate and 90% Jeffreys interval, falling back to average if tiny."""
        peers = at_risk_completed(self.history, age, self.outcome)
        if not peers:
            return Prediction(rate=0.0, low=0.0, high=1.0, group_size=0.0)
        log_amt = math.log(seed.amount_usd)
        band = [p for p in peers if abs(math.log(p.amount_usd) - log_amt) <= LOG_TWO + 1e-9]
        group = band if len(band) >= MIN_BAND_SIZE else peers
        hits = sum(did_raise_by_horizon(p, age, self.outcome) for p in group)
        lo, hi = jeffreys_interval(hits, len(group))
        return Prediction(rate=hits / len(group), low=lo, high=hi, group_size=float(len(band)))


def fit(history: list[Seed], *, outcome: str = "labelled", seed: int = 0) -> SizeBandModel:
    """Fit the half-to-double size-band method on a strictly past history."""
    del seed
    return SizeBandModel(history=list(history), outcome=outcome)
