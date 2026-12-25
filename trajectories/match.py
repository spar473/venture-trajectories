"""Matches Venture Histories startups that raised a similar amount by the same seed age.

Right-side only: reads histories.json facts and never imports funding-dataset code.
"""

import math
from typing import Any

from .dates import as_day, in_words, months_between

LOG_TWO = math.log(2.0)


def first_seed(venture: dict[str, Any]) -> dict[str, Any] | None:
    """Return the first round labelled exactly 'Seed', or None."""
    for rnd in venture["rounds"]:
        if rnd["label"] == "Seed":
            return rnd
    return None


def raised_by(venture: dict[str, Any], seed_date: str, age_months: float) -> float:
    """Cumulative known US$m raised up to age_months after seed_date."""
    sd = as_day(seed_date)
    total = 0.0
    for rnd in venture["rounds"]:
        if (
            rnd["counts_in_total"]
            and rnd["usd_m"] is not None
            and months_between(sd, as_day(rnd["date"])) <= age_months + 1e-9
        ):
            total += float(rnd["usd_m"])
    return round(total, 2)


def seed_summary(venture: dict[str, Any], default_as_of: str) -> dict[str, Any] | None:
    """Compute anchor seed date, elapsed months, Series A timing and stop timing."""
    seed = first_seed(venture)
    if seed is None:
        return None
    sd = as_day(seed["date"])
    as_of = as_day(venture.get("facts_as_of", default_as_of))
    stop = months_between(sd, as_day(venture["stopped_on"])) if venture["stopped_on"] else None
    sa_times = [
        months_between(sd, as_day(r["date"]))
        for r in venture["rounds"]
        if as_day(r["date"]) > sd and r["label"].startswith(("Series ", "Growth"))
    ]
    return {
        "venture": venture,
        "seed": seed,
        "seed_date": seed["date"],
        "seed_usd_m": seed["usd_m"],
        "age_months": months_between(sd, as_of),
        "stop_months": stop,
        "series_a_months": min(sa_times) if sa_times else None,
        "missing": bool(venture["early_rounds_missing"]),
    }


def _status_at_24m(info: dict[str, Any]) -> tuple[str, str, str]:
    sa, stop = info["series_a_months"], info["stop_months"]
    v = info["venture"]
    if stop is not None and stop <= 24.0:
        return "closed_or_sold", f"Closed or sold at {round(stop)} months", _later_text(v, stop, sa)
    if sa is not None and sa <= 24.0:
        return "raised_series_a", f"Raised a Series A at {round(sa)} months", _later_text(v, stop, sa)
    return "still_going", "No Series A found at 24 months", _later_text(v, stop, sa)


def _later_text(venture: dict[str, Any], stop: float | None, sa: float | None) -> str:
    last = venture["rounds"][-1]
    if stop is not None and stop > 24.0:
        return f"{venture['status']} ({in_words(venture['stopped_on'])})"
    if sa is not None and sa > 24.0:
        latest = last["label"]
        if latest.startswith("Series A"):
            return f"Raised a Series A at {round(sa)} months."
        return f"Raised a Series A at {round(sa)} months; latest round {latest} ({last['date'][:4]})."
    if last["label"] != "Seed":
        return f"Latest known round: {last['label']} ({last['date'][:4]})."
    return venture["status"]


def find_look_alikes(
    target: dict[str, Any],
    ventures: list[dict[str, Any]],
    default_as_of: str,
    *,
    age_months: float | None = None,
) -> dict[str, Any]:
    """Find every Venture Histories look-alike at age_months, grouped by 24-month outcome."""
    t_info = seed_summary(target, default_as_of)
    if t_info is None:
        return {
            "eligible": False,
            "reason": "no_seed",
            "age_months": None,
            "own_usd_m": None,
            "groups": _empty_groups(),
            "total": 0,
        }
    if t_info["missing"]:
        return {
            "eligible": False,
            "reason": "early_rounds_missing",
            "age_months": t_info["age_months"],
            "own_usd_m": None,
            "groups": _empty_groups(),
            "total": 0,
        }
    age = t_info["age_months"] if age_months is None else float(age_months)
    own = raised_by(target, t_info["seed_date"], age)
    if own <= 0.0:
        return {
            "eligible": False,
            "reason": "unknown_amount",
            "age_months": age,
            "own_usd_m": None,
            "groups": _empty_groups(),
            "total": 0,
        }

    found: list[tuple[float, dict[str, Any]]] = []
    for other in ventures:
        if other["id"] == target["id"]:
            continue
        p = seed_summary(other, default_as_of)
        if p is None or p["missing"] or p["seed_usd_m"] is None:
            continue
        if not (p["age_months"] >= 24.0 or p["stop_months"] is not None):
            continue
        if p["series_a_months"] is not None and p["series_a_months"] <= age:
            continue
        if p["stop_months"] is not None and p["stop_months"] <= age:
            continue
        theirs = raised_by(other, p["seed_date"], age)
        if theirs <= 0.0 or not (0.5 - 1e-9 <= theirs / own <= 2.0 + 1e-9):
            continue
        group, at_24, later = _status_at_24m(p)
        found.append(
            (
                abs(math.log(theirs / own)),
                {
                    "id": other["id"],
                    "name": other["name"],
                    "industry": other["industry"],
                    "raised_usd_m": theirs,
                    "ratio": round(theirs / own, 2),
                    "group": group,
                    "at_24m": at_24,
                    "later": later,
                    "venture_histories_url": other["venture_histories_url"],
                },
            )
        )
    found.sort(key=lambda pair: (pair[0], pair[1]["name"]))
    groups = _empty_groups()
    for _, item in found:
        groups[item["group"]].append(item)
    return {
        "eligible": True,
        "reason": None,
        "age_months": round(age, 1),
        "own_usd_m": own,
        "total": len(found),
        "too_few": len(found) < 5,
        "groups": groups,
    }


def _empty_groups() -> dict[str, list[dict[str, Any]]]:
    return {"raised_series_a": [], "still_going": [], "closed_or_sold": []}
