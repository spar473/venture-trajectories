"""Pre-committed pass marks, Brier skill scores, calibration and winner selection."""

import math
from typing import Any

import numpy as np

# Pre-committed pass marks (do not alter after reading test-file results).
MIN_BRIER_GAIN_PCT = 2.0
MIN_CALIBRATION_COVERAGE = 0.85
MIN_RAISES_TO_JUDGE = 50
BOOTSTRAP_DRAWS = 1000
CALIBRATION_GROUPS_PER_YEAR = 5
Z_90 = 1.6448536269514722
METHOD_ORDER = ("average", "size_band", "weighted", "monthly", "flow", "trajectory")


def brier_score(probs: np.ndarray, outcomes: np.ndarray) -> float:
    """Mean squared probability error."""
    return math.nan if len(outcomes) == 0 else float(np.mean((probs - outcomes) ** 2))


def paired_brier_gain(
    probs: np.ndarray,
    ref_probs: np.ndarray,
    outcomes: np.ndarray,
    *,
    draws: int = BOOTSTRAP_DRAWS,
    seed: int = 0,
) -> dict[str, float]:
    """Percent lower Brier score than reference, with a paired 90% bootstrap range."""
    n = len(outcomes)
    if n == 0:
        return {"gain_pct": 0.0, "low_pct": 0.0, "high_pct": 0.0}
    err, ref_err = (probs - outcomes) ** 2, (ref_probs - outcomes) ** 2
    ref_mean = float(ref_err.mean())
    gain = 0.0 if ref_mean == 0.0 else 100.0 * (1.0 - float(err.mean()) / ref_mean)
    rng = np.random.default_rng(seed)
    samples = np.empty(draws, dtype=float)
    for idx in range(draws):
        pick = rng.integers(0, n, size=n)
        denom = float(ref_err[pick].mean())
        samples[idx] = 0.0 if denom == 0.0 else 100.0 * (1.0 - float(err[pick].mean()) / denom)
    lo, hi = np.percentile(samples, [5.0, 95.0])
    return {"gain_pct": round(gain, 2), "low_pct": round(float(lo), 2), "high_pct": round(float(hi), 2)}


def calibration_coverage(
    records: list[dict[str, Any]], *, groups_per_year: int = CALIBRATION_GROUPS_PER_YEAR
) -> dict[str, Any]:
    """Share of year-by-size groups whose observed rate falls inside the widened 90% range."""
    by_year: dict[int, list[dict[str, Any]]] = {}
    for rec in records:
        by_year.setdefault(int(rec["year"]), []).append(rec)
    inside = total = 0
    for year in sorted(by_year):
        items = sorted(by_year[year], key=lambda r: float(r["amount_usd"]))
        for idxs in np.array_split(np.arange(len(items)), groups_per_year):
            if len(idxs) == 0:
                continue
            group = [items[int(i)] for i in idxs]
            p_bar = float(np.mean([g["rate"] for g in group]))
            y_bar = float(np.mean([g["y"] for g in group]))
            se_m = float(np.mean([(g["high"] - g["low"]) / (2.0 * Z_90) for g in group]))
            half = Z_90 * math.sqrt(se_m * se_m + p_bar * (1.0 - p_bar) / len(group))
            total += 1
            inside += int(max(0.0, p_bar - half) <= y_bar <= min(1.0, p_bar + half))
    cov = round(inside / total, 4) if total else 0.0
    return {"groups_inside": inside, "groups_total": total, "coverage": cov}


def beats_average(gain: dict[str, float]) -> bool:
    """First pass mark: at least 2% lower Brier score with the whole 90% range above zero."""
    return gain["gain_pct"] >= MIN_BRIER_GAIN_PCT and gain["low_pct"] > 0.0


def holds_across_files(cb_gain: dict[str, float], ai_gain: dict[str, float], ai_raises: int) -> bool:
    """Same direction in both files, or rely on Crunchbase when AI raises < 50."""
    if ai_raises < MIN_RAISES_TO_JUDGE:
        return cb_gain["gain_pct"] > 0.0
    return cb_gain["gain_pct"] > 0.0 and ai_gain["gain_pct"] > 0.0


def choose_winner(
    method_reports: dict[str, dict[str, Any]],
    pairwise_vs_prev: dict[tuple[str, str], dict[str, float]],
) -> dict[str, Any]:
    """Select the simplest passing method, or 'average' if none clears the marks."""
    winner = "average"
    decisions: list[dict[str, Any]] = []
    for name in METHOD_ORDER:
        if name == "average" or name not in method_reports:
            continue
        rep = method_reports[name]
        ok_avg = beats_average(rep["cb_vs_average"])
        ok_cal = rep["cb_calibration"]["coverage"] >= MIN_CALIBRATION_COVERAGE
        ok_both = holds_across_files(rep["cb_vs_average"], rep["ai_vs_average"], rep["ai_raises"])
        passed = ok_avg and ok_cal and ok_both
        if not passed:
            replaces = False
        elif winner == "average":
            replaces, winner = True, name
        else:
            replaces = pairwise_vs_prev.get((name, winner), {"low_pct": 0.0})["low_pct"] > 0.0
            if replaces:
                winner = name
        decisions.append(
            {
                "method": name,
                "passed": passed,
                "beats_average": ok_avg,
                "honest_ranges": ok_cal,
                "holds_both_files": ok_both,
                "replaced_winner": replaces,
            }
        )
    return {"winner": winner, "decisions": decisions}


def summarize_records(
    records: dict[str, list[dict[str, Any]]],
    *,
    draws: int = BOOTSTRAP_DRAWS,
    seed: int = 0,
) -> dict[str, Any]:
    """Summarize Brier score, gains vs average, per-year, non-US and calibration."""
    ref = records["average"]
    y_all = np.array([r["y"] for r in ref], dtype=float)
    ref_p = np.array([r["rate"] for r in ref], dtype=float)
    years = sorted({int(r["year"]) for r in ref})
    summary: dict[str, Any] = {
        "n": len(ref),
        "raises": int(y_all.sum()),
        "rate": round(float(y_all.mean()), 4) if len(y_all) else 0.0,
        "methods": {},
    }
    for name, rows in records.items():
        probs = np.array([r["rate"] for r in rows], dtype=float)
        by_year: dict[str, Any] = {}
        for yr in years:
            mask = np.array([r["year"] == yr for r in rows], dtype=bool)
            yr_raises = int(y_all[mask].sum())
            gain = paired_brier_gain(probs[mask], ref_p[mask], y_all[mask], draws=draws, seed=seed + yr)
            by_year[str(yr)] = {
                "n": int(mask.sum()),
                "raises": yr_raises,
                "judgable": yr_raises >= MIN_RAISES_TO_JUDGE,
                **gain,
            }
        non_us = np.array([not r["is_us"] for r in rows], dtype=bool)
        nu_raises = int(y_all[non_us].sum())
        nu_gain = paired_brier_gain(probs[non_us], ref_p[non_us], y_all[non_us], draws=draws, seed=seed + 99)
        summary["methods"][name] = {
            "brier": round(brier_score(probs, y_all), 5),
            "vs_average": paired_brier_gain(probs, ref_p, y_all, draws=draws, seed=seed),
            "calibration": calibration_coverage(rows),
            "by_year": by_year,
            "non_us": {
                "n": int(non_us.sum()),
                "raises": nu_raises,
                "judgable": nu_raises >= MIN_RAISES_TO_JUDGE,
                **nu_gain,
            },
        }
    return summary
