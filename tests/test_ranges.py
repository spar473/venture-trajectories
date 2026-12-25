"""Tests range table generation, rounding, suppression and schema validity."""

from datetime import date, timedelta
from pathlib import Path

from trajectories.check import schema_problems
from trajectories.ranges import build_ranges_data, round_to_5
from trajectories.seeds import Dataset, Seed

ROOT = Path(__file__).resolve().parent.parent


def test_round_to_5() -> None:
    assert round_to_5(2.4) == 0
    assert round_to_5(2.6) == 5
    assert round_to_5(12.3) == 10
    assert round_to_5(12.8) == 15
    assert round_to_5(100.0) == 100


def test_build_ranges_data_combines_outcomes_and_suppresses_tiny_groups() -> None:
    start = date(2021, 1, 1)
    seeds = [
        Seed(
            f"s{i}",
            start + timedelta(days=i * 10),
            2e6,
            "USA",
            True,
            "ai",
            True,
            12.0 if i < 6 else None,
            10.0 if i == 6 else None,
            None,
            36.0,
        )
        for i in range(40)
    ]
    ds = Dataset("inv", start, date(2025, 1, 1), seeds, ())
    out = build_ranges_data(
        ds,
        "size_band",
        ai_sha256="a" * 64,
        missing_series_a={"with_earlier_a": 37, "total_series_b_plus": 85, "share_pct": 44},
        sizes=[2.0, 12.0],
        ages=[0, 6],
    )
    assert out["grid"]["2.0"][0]["group_size"] == 40
    assert not out["grid"]["2.0"][0]["suppressed"]
    assert out["grid"]["2.0"][0]["unlabelled_rate_pct"] > out["grid"]["2.0"][0]["labelled_rate_pct"]
    assert out["grid"]["12.0"][0]["suppressed"] is True
    assert out["grid"]["12.0"][0]["low_pct"] is None


def test_committed_ranges_json_matches_schema() -> None:
    assert schema_problems(ROOT / "data" / "ranges.json", ROOT / "schema" / "ranges.schema.json") == []
