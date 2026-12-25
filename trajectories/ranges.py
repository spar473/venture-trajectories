"""Builds data/ranges.json from the AI funding file using the winning method in trial.json.

Run: python -m trajectories.ranges --ai local/raw/ai_startup_funding_sample.csv
"""

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from .files import ROOT, read_json, sha256_file, write_json
from .methods import average, flow, monthly, size_band, trajectory, weighted
from .seeds import Dataset, Seed, assign_market_ratios, assign_size_ranks, load_ai_rounds, size_rank_in_window

DEFAULT_AI = ROOT / "local" / "raw" / "ai_startup_funding_sample.csv"
TRIAL_PATH = ROOT / "data" / "trial.json"
OUTPUT = ROOT / "data" / "ranges.json"
CLI_COMMAND = "python -m trajectories.ranges --ai local/raw/ai_startup_funding_sample.csv"
SIZES_USD_M = [round(0.5 * i, 1) for i in range(1, 31)]
AGES_MONTHS = list(range(19))
MIN_CELL_COUNT = 10


def round_to_5(pct: float) -> int:
    """Round a percentage (0 to 100) to the nearest 5."""
    return int(max(0, min(100, 5 * round(pct / 5.0))))


def count_missing_series_a(csv_path: str | Path) -> dict[str, int]:
    """Count AI firms founded since 2021 with Series B+ that also show an earlier Series A."""
    ai = pd.read_csv(csv_path)
    ai["co"] = ai["company_domain"].fillna(ai["company_name"]).astype(str)
    b_plus = set(ai.loc[ai["stage"].astype(str).str.match(r"^Series [B-Z]"), "co"])
    has_a = set(ai.loc[ai["stage"] == "Series A", "co"])
    founded = ai.groupby("co")["founded_year"].first()
    eligible = [co for co in b_plus if pd.notna(founded.get(co)) and float(founded.get(co)) >= 2021]
    with_a = sum(co in has_a for co in eligible)
    share = round(100.0 * with_a / len(eligible)) if eligible else 0
    return {"with_earlier_a": with_a, "total_series_b_plus": len(eligible), "share_pct": share}


def _fit_method(method: str, seeds: list[Seed], outcome: str, seed: int = 0) -> Any:
    if method == "average":
        return average.fit(seeds, outcome=outcome, seed=seed)
    if method == "size_band":
        return size_band.fit(seeds, outcome=outcome, seed=seed)
    if method == "weighted":
        return weighted.fit(seeds, outcome=outcome, seed=seed)
    if method == "monthly":
        return monthly.fit(seeds, outcome=outcome, seed=seed, bootstrap_draws=100)
    if method == "flow":
        return flow.fit(seeds, outcome=outcome, seed=seed, bootstrap_draws=100)
    if method == "trajectory":
        return trajectory.fit(seeds, outcome=outcome, seed=seed, bootstrap_draws=100, allow_industry=False)
    raise ValueError(f"Unknown method '{method}'.")


def build_ranges_data(
    dataset: Dataset,
    method: str,
    *,
    ai_sha256: str,
    missing_series_a: dict[str, int],
    command: str = CLI_COMMAND,
    sizes: list[float] | None = None,
    ages: list[int] | None = None,
) -> dict[str, Any]:
    """Fit method twice (labelled and with unlabelled) and return precomputed grid cells."""
    size_list = sizes if sizes is not None else SIZES_USD_M
    age_list = ages if ages is not None else AGES_MONTHS
    seeds = assign_market_ratios(assign_size_ranks(dataset.seeds), dataset.series_a_dates, dataset.start_date)
    m_lab = _fit_method(method, seeds, "labelled")
    m_un = _fit_method(method, seeds, "with_unlabelled")
    recent_amounts = [s.amount_usd for s in seeds if (dataset.end_date - s.seed_date).days <= 365]
    years = sorted({s.seed_date.year for s in seeds if s.follow_up_months >= 24.0})

    grid: dict[str, list[dict[str, Any]]] = {}
    for size_m in size_list:
        amt = size_m * 1e6
        rank = size_rank_in_window(amt, recent_amounts, min_window=1)
        query = Seed(
            "grid",
            dataset.end_date,
            amt,
            "unknown",
            False,
            "unknown",
            True,
            None,
            None,
            None,
            0.0,
            rank,
            None,
        )
        row: list[dict[str, Any]] = []
        for age in age_list:
            pl, pu = m_lab.predict(query, age=float(age)), m_un.predict(query, age=float(age))
            n_grp = int(round(min(pl.group_size, pu.group_size)))
            if n_grp < MIN_CELL_COUNT:
                row.append({"group_size": n_grp, "suppressed": True, "low_pct": None, "high_pct": None})
            else:
                lo = round_to_5(min(pl.low, pu.low) * 100.0)
                hi = max(5, round_to_5(max(pl.high, pu.high) * 100.0))
                row.append(
                    {
                        "group_size": n_grp,
                        "suppressed": False,
                        "low_pct": lo,
                        "high_pct": hi,
                        "labelled_rate_pct": round(pl.rate * 100.0, 1),
                        "unlabelled_rate_pct": round(pu.rate * 100.0, 1),
                    }
                )
        grid[f"{size_m:.1f}"] = row
    return {
        "command": command,
        "ai_rounds_sha256": ai_sha256,
        "method": method,
        "dataset_start": dataset.start_date.isoformat(),
        "dataset_end": dataset.end_date.isoformat(),
        "seed_years": f"{years[0]} to {years[-1]}" if years else "",
        "missing_series_a": missing_series_a,
        "sizes_usd_m": size_list,
        "ages_months": age_list,
        "grid": grid,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write data/ranges.json using the winning method.")
    parser.add_argument("--ai", type=Path, default=DEFAULT_AI)
    parser.add_argument("--trial", type=Path, default=TRIAL_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    method = str(read_json(args.trial)["winner"])
    data = build_ranges_data(
        load_ai_rounds(args.ai),
        method,
        ai_sha256=sha256_file(args.ai),
        missing_series_a=count_missing_series_a(args.ai),
    )
    write_json(args.output, data)
    print(f"Wrote {args.output.name} using method '{method}'.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
