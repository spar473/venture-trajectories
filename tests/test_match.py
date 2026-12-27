"""Tests look-alike matching rules on invented ventures and the imported snapshot."""

from pathlib import Path

from trajectories.files import read_json
from trajectories.match import find_look_alikes

ROOT = Path(__file__).resolve().parent.parent


def _venture(
    vid: str,
    rounds: list[tuple[str, str, float | None]],
    *,
    missing: bool = False,
    stopped_on: str | None = None,
) -> dict:
    return {
        "id": vid,
        "name": vid.title(),
        "industry": "Software",
        "status": "Closed" if stopped_on else "Active",
        "early_rounds_missing": missing,
        "stopped_on": stopped_on,
        "venture_histories_url": f"https://spar473.github.io/venture-histories/#/venture/{vid}",
        "rounds": [
            {"id": f"{vid}-r{i}", "date": dt, "label": lbl, "usd_m": usd, "counts_in_total": True}
            for i, (dt, lbl, usd) in enumerate(rounds, 1)
        ],
    }


def test_look_alikes_enforces_every_rule() -> None:
    subject = _venture("sub", [("2026-01-01", "Pre-seed", 1.0), ("2026-06-01", "Seed", 2.0)])
    # At 6 months (total 3.0m), valid range is 1.5m to 6.0m.
    good_late_a = _venture("late-a", [("2021-01-01", "Seed", 3.2), ("2023-03-01", "Series A", 12.0)])
    good_early_a = _venture("early-a", [("2022-01-01", "Seed", 2.5), ("2023-01-01", "Series A", 8.0)])
    too_fast_a = _venture("fast-a", [("2022-01-01", "Seed", 3.0), ("2022-05-01", "Series A", 9.0)])
    early_stop = _venture("early-stop", [("2022-01-01", "Seed", 3.0)], stopped_on="2022-04-01")
    missing_peer = _venture("miss", [("2022-01-01", "Seed", 3.0)], missing=True)
    too_young = _venture("young", [("2025-10-01", "Seed", 3.0)])
    too_big = _venture("big", [("2022-01-01", "Seed", 8.0)])

    pool = [subject, good_late_a, good_early_a, too_fast_a, early_stop, missing_peer, too_young, too_big]
    res = find_look_alikes(subject, pool, "2026-12-01")
    assert res["eligible"] and res["total"] == 2 and res["too_few"] is True
    assert [m["id"] for m in res["groups"]["still_going"]] == ["late-a"]
    assert "26 months" in res["groups"]["still_going"][0]["later"]
    assert [m["id"] for m in res["groups"]["raised_series_a"]] == ["early-a"]

    flagged = _venture("flagged", [("2026-01-01", "Seed", 2.0)], missing=True)
    assert find_look_alikes(flagged, pool, "2026-12-01")["reason"] == "early_rounds_missing"


def test_reference_snapshot_matches_expected_counts() -> None:
    snap = read_json(ROOT / "tests" / "reference" / "histories.json")
    by_id = {v["id"]: v for v in snap["ventures"]}
    expected = {
        "seascape": 8,
        "sterling": 7,
        "nextwork": 7,
        "contented": 6,
        "drumbeat": 6,
        "exaba": 4,
        "marloo": 0,
    }
    for vid, count in expected.items():
        res = find_look_alikes(by_id[vid], snap["ventures"], snap["facts_as_of"])
        assert res["total"] == count, f"{vid}: got {res['total']}, expected {count}"
    count_res = find_look_alikes(by_id["count"], snap["ventures"], snap["facts_as_of"])
    assert not count_res["eligible"] and count_res["reason"] == "early_rounds_missing"


def test_closed_peer_and_undated_rounds() -> None:
    subject = _venture("sub", [("2026-06-01", "Seed", 2.0)])
    closed_peer = _venture(
        "closed-peer",
        [("2021-11-01", "Seed", 2.0), ("2022-08-01", "Crowd round", 1.0)],
        stopped_on="2023-10-01",
    )
    closed_peer["status"] = "Entered liquidation"
    undated = _venture("undated", [(None, "Seed", 2.0)])
    res = find_look_alikes(subject, [subject, closed_peer, undated], "2026-12-01")
    assert res["total"] == 1
    item = res["groups"]["closed_or_sold"][0]
    assert "Entered liquidation" in item["later"] and "Crowd round" not in item["later"]
