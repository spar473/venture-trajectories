"""Builds every word, range bar and chart point shown by the site from checked data files."""

from typing import Any

from .match import seed_summary

MIN_GROUP_SIZE = 100


def lookup_cell(ranges_data: dict[str, Any], seed_usd_m: float, age_months: float) -> dict[str, Any]:
    """Return the precomputed cell nearest to seed_usd_m and age_months."""
    sizes = ranges_data["sizes_usd_m"]
    ages = ranges_data["ages_months"]
    size_key = f"{min(sizes, key=lambda s: abs(s - seed_usd_m)):.1f}"
    age_idx = min(range(len(ages)), key=lambda i: abs(ages[i] - age_months))
    return ranges_data["grid"][size_key][age_idx]


def format_range_words(low_pct: int, high_pct: int, group_size: int, method: str) -> tuple[str, str]:
    """Return (short_label, full_sentence) using plain wording without printing zero."""
    short = f"up to {high_pct} in 100" if low_pct == 0 else f"{low_pct} to {high_pct} in 100"
    approx_n = max(10, 10 * round(group_size / 10))
    who = (
        f"about {approx_n} AI seeds at this age"
        if method == "average"
        else f"about {approx_n} similar AI seeds"
    )
    return short, f"Of {who}, roughly {short} raised a Series A within two years."


def decide_range(
    venture: dict[str, Any],
    coverage_by_id: dict[str, dict[str, Any]],
    ranges_data: dict[str, Any],
    default_as_of: str,
) -> dict[str, Any]:
    """Return a shown range or the single plain reason it is held back."""
    info = seed_summary(venture, default_as_of)
    if venture["stopped_on"] or (
        info and (info["age_months"] >= 24.0 or info["series_a_months"] is not None)
    ):
        return {
            "shown": False,
            "reason_code": "resolved",
            "reason": f"Past two years or resolved. See {venture['name']} on Venture Histories.",
        }
    if info is None or info["seed_usd_m"] is None:
        return {
            "shown": False,
            "reason_code": "unknown_seed",
            "reason": "Its seed amount isn't known, so it can't be matched.",
        }
    if not coverage_by_id.get(venture["id"], {}).get("is_ai", False):
        return {
            "shown": False,
            "reason_code": "not_ai",
            "reason": "The recent data covers only AI companies.",
        }
    cell = lookup_cell(ranges_data, float(info["seed_usd_m"]), float(info["age_months"]))
    if cell["suppressed"] or cell["group_size"] < MIN_GROUP_SIZE:
        return {"shown": False, "reason_code": "too_few", "reason": "There aren't enough similar seeds."}
    short, text = format_range_words(
        int(cell["low_pct"]), int(cell["high_pct"]), int(cell["group_size"]), ranges_data["method"]
    )
    return {
        "shown": True,
        "low_pct": cell["low_pct"],
        "high_pct": cell["high_pct"],
        "group_size": cell["group_size"],
        "label": short,
        "text": text,
    }
