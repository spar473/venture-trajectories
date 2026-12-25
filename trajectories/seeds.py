"""Loads past seed rounds from Crunchbase 2013 and AI 2021-2026 files into one shape.

Only manual scripts (trial and ranges) read raw files; tests use small invented CSVs.
"""

from bisect import bisect_left
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from .dates import DAYS_IN_A_MONTH

HARD_CB_CATEGORIES = frozenset(
    [
        "biotech",
        "cleantech",
        "hardware",
        "semiconductor",
        "medical",
        "manufacturing",
        "nanotech",
        "automotive",
        "transportation",
        "health",
        "fashion",
        "hospitality",
        "consulting",
        "real_estate",
        "sports",
    ]
)
CB_END = date(2013, 11, 30)
CB_START = date(2005, 1, 1)
CB_SERIES_CODES = set("abcdefg")
CB_UNLABELLED_CODES = {"unattributed", "partial", "private_equity"}
AI_UNLABELLED_STAGES = {"Undisclosed", "Growth / PE"}


@dataclass(frozen=True)
class Seed:
    """One company's first seed round and what followed it, in a single common format."""

    company_id: str
    seed_date: date
    amount_usd: float
    country: str
    is_us: bool
    industry: str
    is_software: bool
    series_a_months: float | None
    unlabelled_months: float | None
    closed_months: float | None
    follow_up_months: float
    size_rank: float | None = None
    market_ratio: float | None = None

    def event_months(self, outcome: str) -> float | None:
        """Months from seed to the target event, or None if not seen."""
        if outcome == "labelled":
            return self.series_a_months
        if outcome == "with_unlabelled":
            times = [t for t in (self.series_a_months, self.unlabelled_months) if t is not None]
            return min(times) if times else None
        raise ValueError(f"Unknown outcome '{outcome}'. Use 'labelled' or 'with_unlabelled'.")


@dataclass(frozen=True)
class Dataset:
    """A loaded funding file with its date span and Series A announcement dates."""

    name: str
    start_date: date
    end_date: date
    seeds: list[Seed]
    series_a_dates: tuple[date, ...]


def _months(start: date, end: date) -> float:
    return (end - start).days / DAYS_IN_A_MONTH


def _first_event_months(
    events: pd.DataFrame,
    seed_dates: pd.Series,
    col_id: str,
    col_date: str,
    *,
    allow_same_day: bool = False,
) -> pd.Series:
    if events.empty:
        return pd.Series(dtype=float)
    merged = events.merge(seed_dates.rename("_t0"), left_on=col_id, right_index=True)
    mask = merged[col_date] >= merged["_t0"] if allow_same_day else merged[col_date] > merged["_t0"]
    merged = merged[mask]
    if merged.empty:
        return pd.Series(dtype=float)
    first = merged.groupby(col_id)[col_date].min()
    aligned = seed_dates.reindex(first.index)
    return (first - aligned).dt.days / DAYS_IN_A_MONTH


def _opt_float(series: pd.Series, key: object) -> float | None:
    value = series.get(key)
    return float(value) if pd.notna(value) else None


def _before(months: float | None, limit: float) -> float | None:
    return months if months is not None and months < limit else None


def _label(value: object) -> str:
    return str(value) if pd.notna(value) else "unknown"


def load_crunchbase(folder: str | Path) -> Dataset:
    """Read Crunchbase 2013 objects.csv and funding_rounds.csv into a Dataset."""
    path = Path(folder)
    obj = pd.read_csv(
        path / "objects.csv",
        usecols=["id", "entity_type", "category_code", "closed_at", "country_code"],
        low_memory=False,
    )
    obj = obj[obj["entity_type"] == "Company"].set_index("id")
    rnd = pd.read_csv(
        path / "funding_rounds.csv",
        usecols=["object_id", "funded_at", "funding_round_code", "raised_amount_usd"],
        low_memory=False,
    )
    rnd["funded_at"] = pd.to_datetime(rnd["funded_at"], errors="coerce")
    rnd = rnd.dropna(subset=["funded_at"]).sort_values(["object_id", "funded_at"])
    rnd = rnd[rnd["funded_at"] <= pd.Timestamp(CB_END)]
    sa_dates = tuple(
        sorted(
            rnd.loc[
                (rnd["funding_round_code"] == "a") & rnd["object_id"].isin(obj.index), "funded_at"
            ].dt.date.tolist()
        )
    )

    first = (
        rnd.groupby("object_id")
        .first()
        .join(obj[["country_code", "category_code", "closed_at"]], how="inner")
    )
    first = first[
        first["funding_round_code"].isin(["seed", "angel"])
        & (first["raised_amount_usd"] > 0)
        & (first["funded_at"] >= pd.Timestamp(CB_START))
    ].sort_values("funded_at")

    seed_dates = first["funded_at"]
    sa_age = _first_event_months(
        rnd[rnd["funding_round_code"].isin(CB_SERIES_CODES)], seed_dates, "object_id", "funded_at"
    )
    un_age = _first_event_months(
        rnd[rnd["funding_round_code"].isin(CB_UNLABELLED_CODES)], seed_dates, "object_id", "funded_at"
    )
    closed_age = (pd.to_datetime(first["closed_at"], errors="coerce") - seed_dates).dt.days / DAYS_IN_A_MONTH

    seeds: list[Seed] = []
    for cid, row in first.iterrows():
        sday = row["funded_at"].date()
        cat, cc = _label(row["category_code"]), _label(row["country_code"])
        c_m = _opt_float(closed_age, cid)
        if c_m is not None and not (0 < c_m <= _months(sday, CB_END)):
            c_m = None
        sa_m, un_m = _opt_float(sa_age, cid), _opt_float(un_age, cid)
        seeds.append(
            Seed(
                str(cid),
                sday,
                float(row["raised_amount_usd"]),
                cc,
                cc == "USA",
                cat,
                cat not in HARD_CB_CATEGORIES,
                sa_m,
                un_m,
                c_m,
                _months(sday, CB_END),
            )
        )
    return Dataset("crunchbase2013", CB_START, CB_END, seeds, sa_dates)


def load_ai_rounds(csv_path: str | Path) -> Dataset:
    """Read the AI Startup Funding Rounds 2021-2026 sample CSV into a Dataset."""
    ai = pd.read_csv(csv_path)
    ai["d"] = pd.to_datetime(ai["announced_date"])
    ai["co"] = ai["company_domain"].fillna(ai["company_name"]).astype(str)
    # Stable sort preserves source row order on same-day announcements, matching the earlier review.
    ai = ai.sort_values(["co", "d"], kind="mergesort")
    end_date = ai["d"].max().date()
    start_date = ai["d"].min().date()
    sa_dates = tuple(sorted(ai.loc[ai["stage"] == "Series A", "d"].dt.date.tolist()))

    first = ai.drop_duplicates("co").set_index("co")
    first = first[first["stage"].isin(["Seed", "Angel"]) & (first["amount_usd"] > 0)].sort_values("d")
    seed_dates = first["d"]
    is_series_a_plus = ai["stage"].astype(str).str.match(r"^Series [A-Z]")
    # Match the earlier review: same-day Seed and Series A press releases count as age 0.0.
    sa_age = _first_event_months(ai[is_series_a_plus], seed_dates, "co", "d", allow_same_day=True)
    un_age = _first_event_months(ai[ai["stage"].isin(AI_UNLABELLED_STAGES)], seed_dates, "co", "d")

    seeds: list[Seed] = []
    for cid, row in first.iterrows():
        sday = row["d"].date()
        country, sector = _label(row["country"]), _label(row["sector"])
        sa_m, un_m = _opt_float(sa_age, cid), _opt_float(un_age, cid)
        seeds.append(
            Seed(
                str(cid),
                sday,
                float(row["amount_usd"]),
                country,
                country == "United States",
                sector,
                True,
                sa_m,
                un_m,
                None,
                _months(sday, end_date),
            )
        )
    return Dataset("ai_2021_2026", start_date, end_date, seeds, sa_dates)


def history_as_of(seeds: list[Seed], as_of_day: date) -> list[Seed]:
    """Return only what was known strictly before as_of_day, masking every later event."""
    out: list[Seed] = []
    for seed in seeds:
        if seed.seed_date >= as_of_day:
            continue
        elapsed = _months(seed.seed_date, as_of_day)
        out.append(
            replace(
                seed,
                series_a_months=_before(seed.series_a_months, elapsed),
                unlabelled_months=_before(seed.unlabelled_months, elapsed),
                closed_months=_before(seed.closed_months, elapsed),
                follow_up_months=min(seed.follow_up_months, elapsed),
            )
        )
    return out


def size_rank_in_window(amount: float, prior_amounts: list[float], *, min_window: int = 10) -> float | None:
    """Mid-rank of amount among prior seeds, or None when fewer than min_window exist."""
    count = len(prior_amounts)
    if count < min_window:
        return None
    below = sum(value < amount for value in prior_amounts)
    at_or_below = sum(value <= amount for value in prior_amounts)
    return (below + at_or_below) / (2.0 * count)


def assign_size_ranks(seeds: list[Seed], *, min_window: int = 10) -> list[Seed]:
    """Rank each seed against seeds announced in the 365 days strictly before it."""
    ordered = sorted(seeds, key=lambda s: s.seed_date)
    dates_list = [s.seed_date for s in ordered]
    ranked: list[Seed] = []
    for seed in ordered:
        lo = bisect_left(dates_list, seed.seed_date - timedelta(days=365))
        hi = bisect_left(dates_list, seed.seed_date)
        prior = [ordered[i].amount_usd for i in range(lo, hi)]
        ranked.append(
            replace(seed, size_rank=size_rank_in_window(seed.amount_usd, prior, min_window=min_window))
        )
    return ranked


def market_ratio_on(day: date, sorted_sa_dates: list[date], start_date: date) -> float | None:
    """Series A rounds in the past 365 days divided by the 365 days before that."""
    if (day - start_date).days < 730:
        return None
    hi = bisect_left(sorted_sa_dates, day)
    mid = bisect_left(sorted_sa_dates, day - timedelta(days=365))
    lo = bisect_left(sorted_sa_dates, day - timedelta(days=730))
    recent = hi - mid
    prior = mid - lo
    if prior == 0:
        return None
    return recent / prior


def assign_market_ratios(seeds: list[Seed], series_a_dates: tuple[date, ...], start_date: date) -> list[Seed]:
    """Attach the trailing Series A ratio to each seed, using only earlier dates."""
    sorted_sa = sorted(series_a_dates)
    return [
        replace(seed, market_ratio=market_ratio_on(seed.seed_date, sorted_sa, start_date)) for seed in seeds
    ]
