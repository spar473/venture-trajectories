"""Tests for rolling 12-month size ranks and trailing Series A market ratios."""

from datetime import date, timedelta

from trajectories.seeds import Seed, assign_market_ratios, assign_size_ranks, market_ratio_on


def _seed(cid: str, day: date, amount: float) -> Seed:
    return Seed(cid, day, amount, "USA", True, "sw", True, None, None, None, 24.0)


def test_size_rank_uses_only_prior_365_days() -> None:
    start = date(2020, 1, 1)
    # 10 prior seeds from 100k to 1000k inside the preceding 365 days
    prior = [_seed(f"p{i}", start + timedelta(days=30 * i), (i + 1) * 1e5) for i in range(10)]
    old = _seed("old", date(2019, 1, 1), 9e6)  # more than 365 days before target
    target = _seed("t", date(2020, 12, 1), 5.5e5)
    same_day = _seed("s", date(2020, 12, 1), 1e9)
    future = _seed("f", date(2020, 12, 2), 1e9)

    ranked = {s.company_id: s.size_rank for s in assign_size_ranks([old, *prior, target, same_day, future])}
    # Among p0..p9 (1..10), 5.5 is strictly above 5 and <=5 of 10 -> (5 + 5)/20 = 0.5
    assert ranked["t"] == 0.5
    # Earliest seed has fewer than 10 prior seeds
    assert ranked["old"] is None
    assert ranked["p0"] is None


def test_market_ratio_requires_two_full_years_and_excludes_target_day() -> None:
    start = date(2020, 1, 1)
    sa = [
        date(2020, 3, 1),
        date(2020, 9, 1),
        date(2021, 2, 1),
        date(2021, 5, 1),
        date(2021, 8, 1),
        date(2022, 1, 1),  # same day as query: must be excluded
    ]
    # 2020 is a leap year, so 2021-12-30 is 729 days after 2020-01-01 and 2021-12-31 is 730.
    assert market_ratio_on(date(2021, 12, 30), sa, start) is None
    assert market_ratio_on(date(2022, 1, 1), sa, start) == 3 / 2

    seeds = [_seed("early", date(2021, 6, 1), 1e6), _seed("late", date(2022, 1, 1), 1e6)]
    out = {s.company_id: s.market_ratio for s in assign_market_ratios(seeds, tuple(sa), start)}
    assert out["early"] is None
    assert out["late"] == 1.5
