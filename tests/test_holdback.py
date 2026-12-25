"""Tests every rule for holding back a range when evidence is thin or out of scope."""

from trajectories.present import decide_range


def _ranges(group_size: int = 200, low: int = 10, high: int = 20) -> dict:
    cell = {"group_size": group_size, "suppressed": False, "low_pct": low, "high_pct": high}
    return {
        "method": "average",
        "sizes_usd_m": [2.5],
        "ages_months": [10],
        "grid": {"2.5": [cell]},
    }


def _venture(vid: str, rounds: list[dict], *, stopped_on: str | None = None) -> dict:
    return {
        "id": vid,
        "name": vid.title(),
        "stopped_on": stopped_on,
        "early_rounds_missing": False,
        "rounds": rounds,
    }


def test_all_four_holdback_rules_and_valid_case() -> None:
    cov = {"ai": {"is_ai": True}, "non-ai": {"is_ai": False}}
    recent_seed = [{"date": "2026-02-11", "label": "Seed", "usd_m": 2.5, "counts_in_total": True}]
    old_seed = [{"date": "2023-02-11", "label": "Seed", "usd_m": 2.5, "counts_in_total": True}]
    unknown_seed = [{"date": "2026-02-11", "label": "Seed", "usd_m": None, "counts_in_total": True}]
    raised_a = [
        {"date": "2026-02-11", "label": "Seed", "usd_m": 2.5, "counts_in_total": True},
        {"date": "2026-09-01", "label": "Series A", "usd_m": 10.0, "counts_in_total": True},
    ]

    # 1. Past two years or already raised Series A or closed
    assert decide_range(_venture("ai", old_seed), cov, _ranges(), "2026-12-25")["reason_code"] == "resolved"
    assert decide_range(_venture("ai", raised_a), cov, _ranges(), "2026-12-25")["reason_code"] == "resolved"
    assert (
        decide_range(_venture("ai", recent_seed, stopped_on="2026-08-01"), cov, _ranges(), "2026-12-25")[
            "reason_code"
        ]
        == "resolved"
    )
    # 2. Unknown seed amount
    assert (
        decide_range(_venture("ai", unknown_seed), cov, _ranges(), "2026-12-25")["reason_code"]
        == "unknown_seed"
    )
    # 3. Not an AI company
    non_ai = decide_range(_venture("non-ai", recent_seed), cov, _ranges(), "2026-12-25")
    assert non_ai["reason_code"] == "not_ai" and non_ai["reason"] == "No range: not an AI company"
    # 4. Fewer than 100 similar seeds
    assert (
        decide_range(_venture("ai", recent_seed), cov, _ranges(group_size=99), "2026-12-25")["reason_code"]
        == "too_few"
    )
    # Valid case
    shown = decide_range(
        _venture("ai", recent_seed), cov, _ranges(group_size=200, low=0, high=10), "2026-12-25"
    )
    assert shown["shown"] is True and shown["label"] == "up to 10 in 100"
    assert "0 to" not in shown["text"]
