"""Tests for the plain average and half-to-double size-band methods."""

from datetime import date

from trajectories.methods import average, size_band
from trajectories.seeds import Seed, history_as_of


def _seed(cid: str, amount: float, sa_months: float | None, follow_up: float = 30.0) -> Seed:
    return Seed(cid, date(2020, 1, 1), amount, "USA", True, "sw", True, sa_months, None, None, follow_up)


def test_average_conditions_on_age_and_excludes_incomplete() -> None:
    history = [
        _seed("early", 1e6, 3.0),  # raised before age 6 -> excluded at age 6
        _seed("hit", 1e6, 12.0),  # raised between 6 and 24 -> hit at age 6
        _seed("miss1", 1e6, None),
        _seed("miss2", 1e6, 28.0),  # raised after 24 -> miss
        _seed("young", 1e6, None, follow_up=12.0),  # incomplete -> excluded
    ]
    model = average.fit(history)
    p0 = model.predict(_seed("q", 1e6, None), age=0.0)
    assert p0.group_size == 4.0 and abs(p0.rate - 0.5) < 1e-9
    p6 = model.predict(_seed("q", 1e6, None), age=6.0)
    assert p6.group_size == 3.0 and abs(p6.rate - 1.0 / 3.0) < 1e-9
    assert p6.low < p6.rate < p6.high


def test_size_band_matches_half_to_double_and_falls_back() -> None:
    small = [_seed(f"s{i}", 1e6, None) for i in range(6)]
    large = [_seed(f"l{i}", 5e6, 12.0) for i in range(6)]
    model = size_band.fit(small + large)
    pred_small = model.predict(_seed("q1", 1.2e6, None), age=0.0)
    assert pred_small.group_size == 6.0 and pred_small.rate == 0.0
    pred_large = model.predict(_seed("q2", 4.0e6, None), age=0.0)
    assert pred_large.group_size == 6.0 and pred_large.rate == 1.0
    # Tiny band (0 matches) falls back to overall average (0.5) while reporting group_size 0.
    pred_far = model.predict(_seed("q3", 50e6, None), age=0.0)
    assert pred_far.group_size == 0.0 and abs(pred_far.rate - 0.5) < 1e-9


def test_basic_methods_ignore_future_events() -> None:
    base = [_seed(f"c{i}", 2e6, 18.0 if i < 3 else None) for i in range(10)]
    cutoff = date(2021, 1, 1)
    assert average.fit(history_as_of(base, cutoff)).predict(_seed("q", 2e6, None)).rate == 0.0
