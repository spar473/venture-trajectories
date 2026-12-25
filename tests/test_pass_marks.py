"""Tests for pre-committed pass marks, paired Brier gains, calibration and winner selection."""

import numpy as np

from trajectories.score import (
    MIN_BRIER_GAIN_PCT,
    MIN_CALIBRATION_COVERAGE,
    beats_average,
    calibration_coverage,
    choose_winner,
    holds_across_files,
    paired_brier_gain,
)


def test_paired_brier_gain_favours_better_probabilities() -> None:
    y = np.array([0.0, 0.0, 1.0, 1.0] * 25)
    avg = np.full_like(y, 0.5)
    good = np.where(y == 1.0, 0.8, 0.2)
    res = paired_brier_gain(good, avg, y, draws=400, seed=7)
    assert res["gain_pct"] > 80.0
    assert res["low_pct"] > 70.0


def test_beats_average_and_cross_file_rules() -> None:
    assert beats_average({"gain_pct": MIN_BRIER_GAIN_PCT, "low_pct": 0.1, "high_pct": 4.0})
    assert not beats_average({"gain_pct": 1.9, "low_pct": 0.2, "high_pct": 3.5})
    assert not beats_average({"gain_pct": 3.0, "low_pct": -0.1, "high_pct": 6.0})
    assert holds_across_files({"gain_pct": 3.0}, {"gain_pct": -2.0}, ai_raises=49)
    assert not holds_across_files({"gain_pct": 3.0}, {"gain_pct": -2.0}, ai_raises=50)
    assert holds_across_files({"gain_pct": 3.0}, {"gain_pct": 0.5}, ai_raises=60)


def test_calibration_coverage_widens_for_small_groups() -> None:
    records = [
        {"year": 2010, "amount_usd": float(i + 1), "rate": 0.2, "low": 0.15, "high": 0.25, "y": float(i == 0)}
        for i in range(25)
    ]
    cov = calibration_coverage(records, groups_per_year=5)
    assert cov["groups_total"] == 5
    assert cov["coverage"] >= MIN_CALIBRATION_COVERAGE


def test_choose_winner_picks_simplest_passing_method() -> None:
    passing = {
        "cb_vs_average": {"gain_pct": 4.0, "low_pct": 1.5, "high_pct": 6.5},
        "ai_vs_average": {"gain_pct": 3.0, "low_pct": 0.2, "high_pct": 6.0},
        "cb_calibration": {"coverage": 0.90},
        "ai_raises": 69,
    }
    failing_cal = {**passing, "cb_calibration": {"coverage": 0.70}}
    reports = {"size_band": failing_cal, "weighted": passing, "flow": passing}
    ties = {("flow", "weighted"): {"gain_pct": 0.8, "low_pct": -0.4, "high_pct": 2.0}}
    result = choose_winner(reports, ties)
    assert result["winner"] == "weighted"

    strong = {("flow", "weighted"): {"gain_pct": 2.0, "low_pct": 0.5, "high_pct": 3.5}}
    assert choose_winner(reports, strong)["winner"] == "flow"
    assert choose_winner({"size_band": failing_cal}, {})["winner"] == "average"
