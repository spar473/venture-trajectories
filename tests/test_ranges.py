"""Tests range table generation, rounding, suppression and schema validity."""

from datetime import date, timedelta
from pathlib import Path

from trajectories.check import schema_problems
from trajectories.files import read_json
from trajectories.ranges import build_ranges_data, round_down_5, round_up_5
from trajectories.seeds import Dataset, Seed

ROOT = Path(__file__).resolve().parent.parent


def _assert_not_narrower(ranges: dict) -> None:
    for row in ranges["grid"].values():
        for cell in row:
            if not cell["suppressed"]:
                assert cell["low_pct"] % 5 == 0 and cell["high_pct"] % 5 == 0
                assert cell["low_pct"] <= cell["raw_low_pct"]
                assert cell["high_pct"] >= cell["raw_high_pct"]


def test_round_outward_to_5() -> None:
    assert round_down_5(0.0) == 0
    assert round_down_5(4.9) == 0
    assert round_down_5(5.0) == 5
    assert round_down_5(7.83) == 5
    assert round_down_5(100.0) == 100
    assert round_up_5(0.0) == 0
    assert round_up_5(0.1) == 5
    assert round_up_5(5.0) == 5
    assert round_up_5(10.0) == 10
    assert round_up_5(16.58) == 20
    assert round_up_5(100.0) == 100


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
    _assert_not_narrower(out)


def test_committed_ranges_json_matches_schema_and_never_narrows() -> None:
    assert schema_problems(ROOT / "data" / "ranges.json", ROOT / "schema" / "ranges.schema.json") == []
    _assert_not_narrower(read_json(ROOT / "data" / "ranges.json"))
