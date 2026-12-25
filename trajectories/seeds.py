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
CB_END, CB_START = date(2013, 11, 30), date(2005, 1, 1)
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


def _before(months: float | None, limit: float) -> float | None:
    return months if months is not None and months < limit else None


def _opt_float(series: pd.Series, key: object) -> float | None:
    value = series.get(key)
    return float(value) if pd.notna(value) else None


def _first_event_months(
    events: pd.DataFrame, seed_dates: pd.Series, id_col: str, dt_col: str, *, same_day: bool = False
) -> pd.Series:
    if events.empty:
        return pd.Series(dtype=float)
    merged = events.merge(seed_dates.rename("_t0"), left_on=id_col, right_index=True)
    merged = merged[merged[dt_col] >= merged["_t0"] if same_day else merged[dt_col] > merged["_t0"]]
    if merged.empty:
        return pd.Series(dtype=float)
    first = merged.groupby(id_col)[dt_col].min()
    return (first - seed_dates.reindex(first.index)).dt.days / DAYS_IN_A_MONTH


def _rows_to_seeds(
    first: pd.DataFrame,
    cols: tuple[str, str, str, str],
    sa_age: pd.Series,
    un_age: pd.Series,
    end_date: date,
    *,
    us_label: str,
    closed_age: pd.Series | None = None,
    hard_set: frozenset[str] = frozenset(),
) -> list[Seed]:
    dt_col, amt_col, cc_col, ind_col = cols
    seeds: list[Seed] = []
    for cid, row in first.iterrows():
        sday = row[dt_col].date()
        cc = str(row[cc_col]) if pd.notna(row[cc_col]) else "unknown"
        ind = str(row[ind_col]) if pd.notna(row[ind_col]) else "unknown"
        follow = _months(sday, end_date)
        c_m = _opt_float(closed_age, cid) if closed_age is not None else None
        if c_m is not None and not (0 < c_m <= follow):
            c_m = None
        seeds.append(
            Seed(
                str(cid),
                sday,
                float(row[amt_col]),
                cc,
                cc == us_label,
                ind,
                ind not in hard_set,
                _opt_float(sa_age, cid),
                _opt_float(un_age, cid),
                c_m,
                follow,
            )
        )
    return seeds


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
    sa_mask = (rnd["funding_round_code"] == "a") & rnd["object_id"].isin(obj.index)
    sa_dates = tuple(sorted(rnd.loc[sa_mask, "funded_at"].dt.date.tolist()))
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
    sd = first["funded_at"]
    sa_age = _first_event_months(
        rnd[rnd["funding_round_code"].isin(CB_SERIES_CODES)], sd, "object_id", "funded_at"
    )
    un_age = _first_event_months(
        rnd[rnd["funding_round_code"].isin(CB_UNLABELLED_CODES)], sd, "object_id", "funded_at"
    )
    closed_age = (pd.to_datetime(first["closed_at"], errors="coerce") - sd).dt.days / DAYS_IN_A_MONTH
    seeds = _rows_to_seeds(
        first,
        ("funded_at", "raised_amount_usd", "country_code", "category_code"),
        sa_age,
        un_age,
        CB_END,
        us_label="USA",
        closed_age=closed_age,
        hard_set=HARD_CB_CATEGORIES,
    )
    return Dataset("crunchbase2013", CB_START, CB_END, seeds, sa_dates)


def load_ai_rounds(csv_path: str | Path) -> Dataset:
    """Read the AI Startup Funding Rounds 2021-2026 sample CSV into a Dataset."""
    ai = pd.read_csv(csv_path)
    ai["d"] = pd.to_datetime(ai["announced_date"])
    ai["co"] = ai["company_domain"].fillna(ai["company_name"]).astype(str)
    # Stable sort preserves source row order on same-day announcements, matching the earlier review.
    ai = ai.sort_values(["co", "d"], kind="mergesort")
    start_date, end_date = ai["d"].min().date(), ai["d"].max().date()
    sa_dates = tuple(sorted(ai.loc[ai["stage"] == "Series A", "d"].dt.date.tolist()))
    first = ai.drop_duplicates("co").set_index("co")
    first = first[first["stage"].isin(["Seed", "Angel"]) & (first["amount_usd"] > 0)].sort_values("d")
    sd = first["d"]
    sa_age = _first_event_months(
        ai[ai["stage"].astype(str).str.match(r"^Series [A-Z]")], sd, "co", "d", same_day=True
    )
    un_age = _first_event_months(ai[ai["stage"].isin(AI_UNLABELLED_STAGES)], sd, "co", "d")
    seeds = _rows_to_seeds(
        first, ("d", "amount_usd", "country", "sector"), sa_age, un_age, end_date, us_label="United States"
    )
    return Dataset("ai_2021_2026", start_date, end_date, seeds, sa_dates)


def history_as_of(seeds: list[Seed], as_of_day: date) -> list[Seed]:
    """Return only what was known strictly before as_of_day, masking every later event."""
    return [
        replace(
            s,
            series_a_months=_before(s.series_a_months, (el := _months(s.seed_date, as_of_day))),
            unlabelled_months=_before(s.unlabelled_months, el),
            closed_months=_before(s.closed_months, el),
            follow_up_months=min(s.follow_up_months, el),
        )
        for s in seeds
        if s.seed_date < as_of_day
    ]


def size_rank_in_window(amount: float, prior_amounts: list[float], *, min_window: int = 10) -> float | None:
    """Mid-rank of amount among prior seeds, or None when fewer than min_window exist."""
    count = len(prior_amounts)
    if count < min_window:
        return None
    return (sum(v < amount for v in prior_amounts) + sum(v <= amount for v in prior_amounts)) / (2.0 * count)


def assign_size_ranks(seeds: list[Seed], *, min_window: int = 10) -> list[Seed]:
    """Rank each seed against seeds announced in the 365 days strictly before it."""
    ordered = sorted(seeds, key=lambda s: s.seed_date)
    dates_list = [s.seed_date for s in ordered]
    out: list[Seed] = []
    for seed in ordered:
        lo, hi = (
            bisect_left(dates_list, seed.seed_date - timedelta(days=365)),
            bisect_left(dates_list, seed.seed_date),
        )
        out.append(
            replace(
                seed,
                size_rank=size_rank_in_window(
                    seed.amount_usd, [ordered[i].amount_usd for i in range(lo, hi)], min_window=min_window
                ),
            )
        )
    return out


def market_ratio_on(day: date, sorted_sa_dates: list[date], start_date: date) -> float | None:
    """Series A rounds in the past 365 days divided by the 365 days before that."""
    if (day - start_date).days < 730:
        return None
    hi = bisect_left(sorted_sa_dates, day)
    mid = bisect_left(sorted_sa_dates, day - timedelta(days=365))
    lo = bisect_left(sorted_sa_dates, day - timedelta(days=730))
    return (hi - mid) / (mid - lo) if (mid - lo) > 0 else None


def assign_market_ratios(seeds: list[Seed], series_a_dates: tuple[date, ...], start_date: date) -> list[Seed]:
    """Attach the trailing Series A ratio to each seed, using only earlier dates."""
    sorted_sa = sorted(series_a_dates)
    return [replace(s, market_ratio=market_ratio_on(s.seed_date, sorted_sa, start_date)) for s in seeds]
