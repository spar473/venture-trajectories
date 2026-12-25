"""Runs walk-forward method tests on both funding files and writes data/trial.json.

Run: python -m trajectories.trial --cb local/raw/crunchbase2013 --ai local/raw/ai_startup_funding_sample.csv
"""

import argparse
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import methods, score, seeds
from .dates import DAYS_IN_A_MONTH
from .files import ROOT, sha256_file, write_json

Fitter = Callable[[list[seeds.Seed], str, int], methods.FittedMethod]
DEFAULT_CB = ROOT / "local" / "raw" / "crunchbase2013"
DEFAULT_AI = ROOT / "local" / "raw" / "ai_startup_funding_sample.csv"
OUTPUT = ROOT / "data" / "trial.json"
CLI_COMMAND = (
    "python -m trajectories.trial --cb local/raw/crunchbase2013 --ai local/raw/ai_startup_funding_sample.csv"
)


def _with_features(ds: seeds.Dataset) -> seeds.Dataset:
    ranked = seeds.assign_size_ranks(ds.seeds)
    featured = seeds.assign_market_ratios(ranked, ds.series_a_dates, ds.start_date)
    return seeds.Dataset(ds.name, ds.start_date, ds.end_date, featured, ds.series_a_dates)


def _ask_month_start(seed_date: date, age_months: float) -> date:
    ask = pd.Timestamp(seed_date) + pd.Timedelta(days=int(round(age_months * DAYS_IN_A_MONTH)))
    return date(ask.year, ask.month, 1)


def walk_forward_predict(
    dataset: seeds.Dataset,
    fitters: dict[str, Fitter],
    start_year: int,
    end_year: int,
    *,
    age: float = 0.0,
    outcome: str = "labelled",
    seed: int = 0,
) -> dict[str, list[dict[str, Any]]]:
    """Score fitters strictly forward in time; every fitter sees identical monthly history."""
    test_seeds = [
        s
        for s in sorted(dataset.seeds, key=lambda x: (x.seed_date, x.company_id))
        if start_year <= s.seed_date.year <= end_year
        and s.follow_up_months >= 24.0
        and methods.is_at_risk(s, age, outcome)
    ]
    records: dict[str, list[dict[str, Any]]] = {name: [] for name in fitters}
    cache: dict[date, dict[str, methods.FittedMethod]] = {}
    for item in test_seeds:
        cutoff = _ask_month_start(item.seed_date, age)
        if cutoff not in cache:
            hist = seeds.history_as_of(dataset.seeds, cutoff)
            cache[cutoff] = {name: fn(hist, outcome, seed) for name, fn in fitters.items()}
        y_val = float(methods.did_raise_by_horizon(item, age, outcome))
        for name, model in cache[cutoff].items():
            p = model.predict(item, age=age)
            records[name].append(
                {
                    "company_id": item.company_id,
                    "year": item.seed_date.year,
                    "is_us": item.is_us,
                    "amount_usd": item.amount_usd,
                    "y": y_val,
                    "rate": float(p.rate),
                    "low": float(p.low),
                    "high": float(p.high),
                    "group_size": float(p.group_size),
                }
            )
    return records


def _cb_baseline(cb_folder: str | Path) -> tuple[int, int, dict[str, float]]:
    cb = seeds.load_crunchbase(cb_folder)
    usable = [s for s in cb.seeds if s.follow_up_months >= 24.0]
    test_n = sum(s.seed_date >= date(2010, 1, 1) for s in usable)
    if len(usable) != 4458 or test_n != 2480:
        raise ValueError(f"Expected 4458/2480 CB seeds, got {len(usable)}/{test_n}.")
    rng = np.random.default_rng(5)
    ls = np.array([np.log(s.amount_usd) for s in usable])
    done_s = pd.Series([pd.Timestamp(s.seed_date) for s in usable]) + pd.DateOffset(months=24)
    done = done_s.dt.date.to_numpy()
    order = np.argsort(done, kind="stable")
    y_all = np.array([float(s.series_a_months is not None and s.series_a_months <= 24.0) for s in usable])
    preds: dict[str, list[float]] = {k: [] for k in ("avg", "3", "10", "40", "100", "band")}
    ys: list[float] = []
    for idx, item in enumerate(usable):
        if item.seed_date < date(2010, 1, 1):
            continue
        ok = order[done[order] <= item.seed_date][-500:]
        dist = np.abs(ls[ok] - ls[idx])
        near = ok[np.lexsort((rng.random(len(ok)), dist))]
        base = float(y_all[ok].mean())
        ys.append(float(y_all[idx]))
        preds["avg"].append(base)
        for k in (3, 10, 40, 100):
            preds[str(k)].append(float(y_all[near[:k]].mean()))
        band = ok[dist <= np.log(2)]
        preds["band"].append(float(y_all[band].mean()) if len(band) >= 5 else base)
    y_arr = np.array(ys)
    b_avg = float(np.mean((np.array(preds["avg"]) - y_arr) ** 2))
    gains = {
        k: round(100 * (1 - float(np.mean((np.array(v) - y_arr) ** 2)) / b_avg), 1)
        for k, v in preds.items()
        if k != "avg"
    }
    for key, target in (("3", -30.0), ("10", -5.0), ("40", 2.0), ("100", 4.0), ("band", 4.0)):
        if abs(gains[key] - target) > 3.0:
            raise ValueError(f"CB baseline '{key}' gain {gains[key]}% drifted from {target}%.")
    return len(usable), test_n, gains


def _ai_baseline(ai_csv: str | Path) -> tuple[str, str]:
    ai = seeds.load_ai_rounds(ai_csv)
    age = round((date(2026, 12, 25) - date(2026, 2, 11)).days / DAYS_IN_A_MONTH, 1)
    band = [
        s
        for s in ai.seeds
        if s.follow_up_months >= 24.0 and abs(np.log(s.amount_usd / 2.48e6)) <= np.log(2) + 1e-9
    ]
    lab = [s for s in band if not (s.series_a_months is not None and s.series_a_months <= age)]
    lab_hit = sum(s.series_a_months is not None and s.series_a_months <= 24.0 for s in lab)
    unlab = [s for s in lab if not (s.unlabelled_months is not None and s.unlabelled_months <= age)]
    unlab_hit = sum(methods.did_raise_by_horizon(s, age, "with_unlabelled") for s in unlab)
    if (lab_hit, len(lab)) != (12, 201) or (unlab_hit, len(unlab)) != (22, 196):
        raise ValueError(f"AI baseline mismatch: got {lab_hit}/{len(lab)} and {unlab_hit}/{len(unlab)}.")
    return f"{lab_hit} of {len(lab)}", f"{unlab_hit} of {len(unlab)}"


def verify_baselines(cb_folder: str | Path, ai_csv: str | Path) -> dict[str, Any]:
    """Verify the five expected baseline counts and scores from the earlier review."""
    cb_n, cb_test, gains = _cb_baseline(cb_folder)
    ai_lab, ai_un = _ai_baseline(ai_csv)
    return {
        "cb_usable": cb_n,
        "cb_test_2010_2011": cb_test,
        "cb_brier_gains_pct": gains,
        "ai_contented_labelled": ai_lab,
        "ai_contented_with_unlabelled": ai_un,
    }


def _pairwise_table(records: dict[str, list[dict[str, Any]]], seed: int) -> dict[str, dict[str, float]]:
    y_all = np.array([r["y"] for r in records["average"]], dtype=float)
    out: dict[str, dict[str, float]] = {}
    for i, m1 in enumerate(score.METHOD_ORDER):
        for m2 in score.METHOD_ORDER[:i]:
            p1 = np.array([r["rate"] for r in records[m1]], dtype=float)
            p2 = np.array([r["rate"] for r in records[m2]], dtype=float)
            out[f"{m1}_vs_{m2}"] = score.paired_brier_gain(p1, p2, y_all, seed=seed)
    return out


def run_trial(cb_folder: Path = DEFAULT_CB, ai_csv: Path = DEFAULT_AI, seed: int = 0) -> dict[str, Any]:
    """Run baselines and walk-forward trials across both datasets, ages and outcomes."""
    baselines = verify_baselines(cb_folder, ai_csv)
    cb, ai = _with_features(seeds.load_crunchbase(cb_folder)), _with_features(seeds.load_ai_rounds(ai_csv))
    datasets: dict[str, Any] = {"crunchbase2013": {}, "ai_2021_2026": {}}
    cb_main: dict[str, list[dict[str, Any]]] = {}
    for name, ds, y0, y1, ind in (
        ("crunchbase2013", cb, 2010, 2011, True),
        ("ai_2021_2026", ai, 2023, 2024, False),
    ):
        for outcome in ("labelled", "with_unlabelled"):
            datasets[name][outcome] = {}
            for age in (0, 6, 12):
                fitters = methods.make_fitters(allow_industry=ind)
                recs = walk_forward_predict(ds, fitters, y0, y1, age=float(age), outcome=outcome, seed=seed)
                datasets[name][outcome][f"age_{age}"] = score.summarize_records(recs, seed=seed)
                if name == "crunchbase2013" and outcome == "labelled" and age == 0:
                    cb_main = recs
    pw = _pairwise_table(cb_main, seed=seed)
    pw_t = {(k.split("_vs_")[0], k.split("_vs_")[1]): v for k, v in pw.items()}
    cb0, ai0 = datasets["crunchbase2013"]["labelled"]["age_0"], datasets["ai_2021_2026"]["labelled"]["age_0"]
    reps = {
        m: {
            "cb_vs_average": cb0["methods"][m]["vs_average"],
            "ai_vs_average": ai0["methods"][m]["vs_average"],
            "cb_calibration": cb0["methods"][m]["calibration"],
            "ai_raises": ai0["raises"],
        }
        for m in score.METHOD_ORDER
        if m != "average"
    }
    verdict = score.choose_winner(reps, pw_t)
    return {
        "command": CLI_COMMAND,
        "seed": seed,
        "raw_fingerprints": {
            "crunchbase_objects_sha256": sha256_file(cb_folder / "objects.csv"),
            "crunchbase_rounds_sha256": sha256_file(cb_folder / "funding_rounds.csv"),
            "ai_rounds_sha256": sha256_file(ai_csv),
        },
        "pass_marks": {
            "min_brier_gain_pct": score.MIN_BRIER_GAIN_PCT,
            "min_calibration_coverage": score.MIN_CALIBRATION_COVERAGE,
            "min_raises_to_judge": score.MIN_RAISES_TO_JUDGE,
            "bootstrap_draws": score.BOOTSTRAP_DRAWS,
            "calibration_groups_per_year": score.CALIBRATION_GROUPS_PER_YEAR,
        },
        "baselines": baselines,
        "winner": verdict["winner"],
        "decisions": verdict["decisions"],
        "datasets": datasets,
        "pairwise_cb_labelled_age0": pw,
        "trajectory_steps": {
            "crunchbase2013": list(
                methods.trajectory.fit(
                    cb.seeds, outcome="labelled", bootstrap_draws=0, allow_industry=True
                ).steps
            ),
            "ai_2021_2026": list(
                methods.trajectory.fit(
                    ai.seeds, outcome="labelled", bootstrap_draws=0, allow_industry=False
                ).steps
            ),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score all six methods and write data/trial.json.")
    parser.add_argument("--cb", type=Path, default=DEFAULT_CB)
    parser.add_argument("--ai", type=Path, default=DEFAULT_AI)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    result = run_trial(args.cb, args.ai, seed=args.seed)
    write_json(args.output, result)
    print(f"Wrote {args.output.name}. Winner: {result['winner']}.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
