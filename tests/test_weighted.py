"""Tests for Gaussian rank-weighted rate and shrinkage toward the average."""

from datetime import date, timedelta

from trajectories.methods import weighted
from trajectories.seeds import Seed


def _seed(cid: str, rank: float, sa_months: float | None, day: date | None = None) -> Seed:
    when = day or date(2020, 1, 1)
    return Seed(cid, when, 2e6, "USA", True, "sw", True, sa_months, None, None, 30.0, size_rank=rank)


def test_contented_shrinkage_example_matches_exact_values() -> None:
    # Equal weights: 12 of 201 with k = 40 and p0 = 0.10 -> 6.6%, range 4.2% to 9.5%.
    rate, lo, hi = weighted.shrink_rate(p_hat=12 / 201, n_eff=201.0, p0=0.10, k=40.0)
    assert round(rate * 100, 1) == 6.6
    assert round(lo * 100, 1) == 4.2
    assert round(hi * 100, 1) == 9.5


def test_weighted_decays_with_rank_distance() -> None:
    low = [_seed(f"l{i}", 0.1, None) for i in range(50)]
    high = [_seed(f"h{i}", 0.9, 12.0) for i in range(50)]
    model = weighted.fit(low + high, h=0.12, k=10.0)
    pred_low = model.predict(_seed("ql", 0.1, None))
    pred_high = model.predict(_seed("qh", 0.9, None))
    assert pred_low.rate < 0.15
    assert pred_high.rate > 0.85
    assert 40.0 < pred_low.group_size < 60.0


def test_weighted_tunes_inside_history_and_separates_ranks() -> None:
    start = date(2020, 1, 1)
    history = []
    for i in range(120):
        rank = (i % 10) / 9.0
        raised = 12.0 if rank > 0.6 else None
        history.append(_seed(f"c{i}", rank, raised, day=start + timedelta(days=i * 3)))
    model = weighted.fit(history)
    assert model.h in weighted.H_GRID
    assert model.k in weighted.K_GRID
    assert model.predict(_seed("q1", 0.1, None)).rate < model.predict(_seed("q2", 0.9, None)).rate
