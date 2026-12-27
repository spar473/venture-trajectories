"""Builds every word, range bar and chart point shown by the site from checked data files."""

from typing import Any

from .dates import as_day, in_words, months_between, precision
from .match import find_look_alikes, raised_by, seed_summary

MIN_GROUP_SIZE = 100
COUNTRY = {"NZ": "New Zealand", "AU": "Australia"}
# Mirrors score.METHOD_ORDER so present.py stays free of numpy/scipy imports.
RANGE_ORDER = ("average", "size_band", "weighted", "monthly", "flow", "trajectory")
METHOD_LABELS = {
    "average": "Plain average",
    "size_band": "Size band (half to double)",
    "weighted": "Weighted by size rank",
    "monthly": "Month-by-month logistic",
    "flow": "Flow model (exact rates)",
    "trajectory": "Flow with size and market",
}


def lookup_cell(ranges_data: dict[str, Any], seed_usd_m: float, age_months: float) -> dict[str, Any]:
    """Return the precomputed cell nearest to seed_usd_m and age_months."""
    sizes, ages = ranges_data["sizes_usd_m"], ranges_data["ages_months"]
    key = f"{min(sizes, key=lambda s: abs(s - seed_usd_m)):.1f}"
    return ranges_data["grid"][key][min(range(len(ages)), key=lambda i: abs(ages[i] - age_months))]


def format_range_words(low_pct: int, high_pct: int, group_size: int, method: str) -> tuple[str, str]:
    """Return (short_label, full_sentence) using plain wording without printing zero."""
    if low_pct == 0:
        short = f"up to {high_pct} in 100"
    elif low_pct == high_pct:
        short = f"about {high_pct} in 100"
    else:
        short = f"{low_pct} to {high_pct} in 100"
    n_approx = max(10, 10 * round(group_size / 10))
    who = "AI seeds at this age" if method == "average" else "similar AI seeds"
    return short, f"Of about {n_approx} {who}, roughly {short} raised a Series A within two years."


def place(v: dict[str, Any]) -> str:
    """Format venture location without repeating the country when city already names it."""
    if v.get("place"):
        return str(v["place"])
    country = COUNTRY[v["country"]]
    return v["city"] if country in v["city"] or "NZ" in v["city"] else f"{v['city']}, {country}"


def _holdback(code: str, reason: str, **extra: Any) -> dict[str, Any]:
    return {"shown": False, "reason_code": code, "reason": reason, **extra}


def _cell_view(cell: dict[str, Any], method: str) -> dict[str, Any]:
    n = int(cell["group_size"])
    if cell["suppressed"] or n < MIN_GROUP_SIZE:
        return _holdback("too_few", "There aren't enough similar seeds.", group_size=n)
    lo, hi = int(cell["low_pct"]), int(cell["high_pct"])
    label, text = format_range_words(lo, hi, n, method)
    return {"shown": True, "low_pct": lo, "high_pct": hi, "group_size": n, "label": label, "text": text}


def decide_range(
    venture: dict[str, Any],
    coverage_by_id: dict[str, dict[str, Any]],
    ranges_data: dict[str, Any],
    default_as_of: str,
    *,
    age_months: float | None = None,
) -> dict[str, Any]:
    """Return a shown range or the single plain reason it is held back."""
    info = seed_summary(venture, default_as_of)
    resolved = f"Past two years or resolved. See {venture['name']} on Venture Histories."
    if info is None:
        if age_months is None and venture["stopped_on"]:
            return _holdback("resolved", resolved)
        return _holdback("unknown_seed", "Its seed amount isn't known, so it can't be matched.")
    stop, sa, live = info["stop_months"], info["series_a_months"], float(info["age_months"])
    if age_months is not None and age_months > live + 1e-9 and (stop is None or stop > live):
        return _holdback("not_reached", f"Not {int(round(age_months))} months since its seed yet.")
    age = live if age_months is None else float(age_months)
    if age >= 24.0 or (stop is not None and (age_months is None or stop <= age)):
        return _holdback("resolved", resolved)
    if sa is not None and (age_months is None or sa <= age):
        return _holdback("resolved", resolved)
    if info["seed_usd_m"] is None:
        return _holdback("unknown_seed", "Its seed amount isn't known, so it can't be matched.")
    if venture["id"] not in coverage_by_id:
        return _holdback("resolved", f"Older venture. See {venture['name']} on Venture Histories.")
    if not coverage_by_id[venture["id"]].get("is_ai", False):
        return _holdback("not_ai", "No range: not an AI company")
    return _cell_view(lookup_cell(ranges_data, float(info["seed_usd_m"]), age), ranges_data["method"])


def ranges_overlap(left: dict[str, Any], right: dict[str, Any]) -> bool:
    """True when both ranges are shown and their intervals touch or overlap."""
    if not (left.get("shown") and right.get("shown")):
        return False
    return left["low_pct"] <= right["high_pct"] and right["low_pct"] <= left["high_pct"]


def _curve(venture: dict[str, Any], seed_date: str, end_months: float) -> list[list[float]]:
    sd, total, pts = as_day(seed_date), 0.0, []
    for rnd in venture["rounds"]:
        if not rnd.get("date") or precision(rnd["date"]) is None:
            continue
        m = months_between(sd, as_day(rnd["date"]))
        total += float(rnd["usd_m"]) if rnd["counts_in_total"] and rnd["usd_m"] is not None else 0.0
        if m >= 0.0 and total > 0.0:
            pts.append([round(m, 1), round(total, 2)])
    if pts and pts[-1][0] < end_months:
        pts.append([round(end_months, 1), round(total, 2)])
    return pts


def _fmt_usd(amount_m: float | None) -> str:
    if amount_m is None:
        return "Not known"
    return f"US${amount_m:.1f}m" if amount_m >= 10 else f"US${amount_m:.2f}m"


def _gap_text(v: dict[str, Any], seed_date: str, max_age: float) -> str:
    sd = as_day(seed_date)
    dated = [r for r in v["rounds"] if r.get("date") and precision(r["date"]) is not None]
    dated = [r for r in dated if months_between(sd, as_day(r["date"])) <= max_age + 1e-9]
    if len(dated) < 2:
        return "No dated rounds yet" if not dated else "1 round so far"
    gap = round(months_between(as_day(dated[-2]["date"]), as_day(dated[-1]["date"])))
    return f"{gap} month{'' if gap == 1 else 's'} ({dated[-2]['label']} to {dated[-1]['label']})"


def _compare_ages(v: dict[str, Any], info: dict[str, Any], ctx: tuple[Any, ...]) -> dict[str, Any]:
    all_v, _, cov, ranges, as_of = ctx
    stop, live = info["stop_months"], float(info["age_months"])
    end_m, out = round(float(stop if stop is not None else live), 1), {}
    for key, age in (("6", 6.0), ("12", 12.0), ("24", 24.0), ("today", end_m)):
        rng = decide_range(v, cov, ranges, as_of, age_months=None if key == "today" else age)
        stopped_before = stop is not None and key != "today" and age > stop + 1e-9
        ok = key == "today" or (live >= age and not stopped_before)
        if ok:
            amt = raised_by(v, info["seed_date"], age)
            lk = find_look_alikes(v, all_v, as_of, age_months=age)
            vals = (round(age, 1), amt, _fmt_usd(amt or None), lk["total"] if lk["eligible"] else None)
            gap = _gap_text(v, info["seed_date"], age)
        elif stopped_before and stop is not None:
            vals, gap = (
                (age, None, f"Stopped at {round(stop)} months", None),
                f"Stopped at {round(stop)} months",
            )
        else:
            vals, gap = (age, None, "Not reached yet", None), f"{round(live)} months since seed"
        cols = (
            "reached",
            "age_months",
            "raised_usd_m",
            "raised_text",
            "look_alike_count",
            "gap_text",
            "range",
        )
        out[key] = dict(zip(cols, (ok, *vals, gap, rng), strict=True))
    return out


def _base_entry(v: dict[str, Any], info: dict[str, Any], ctx: tuple[Any, ...], cap: float = 999.0) -> dict:
    end_m = round(float(info["stop_months"] if info["stop_months"] is not None else info["age_months"]), 1)
    core = {k: v[k] for k in ("id", "name", "industry", "venture_histories_url")}
    core["seed_date"], core["seed_size_text"] = info["seed_date"], _fmt_usd(info["seed_usd_m"])
    core["age_months"], core["curve"] = end_m, _curve(v, info["seed_date"], min(end_m, cap))
    core["compare_ages"] = _compare_ages(v, info, ctx)
    return core


def _peer_curves(alike: dict[str, Any], by_id: dict[str, dict[str, Any]], as_of: str) -> list[dict[str, Any]]:
    curves = []
    for item in (it for grp in alike["groups"].values() for it in grp):
        pv = by_id[item["id"]]
        pi = seed_summary(pv, as_of)
        if pi is None:
            continue
        p_end = float(pi["stop_months"] if pi["stop_months"] is not None else pi["age_months"])
        c = _curve(pv, pi["seed_date"], min(p_end, 48.0))
        curves.append(
            {**item, "curve": c, "end_months": round(p_end, 1), "stopped": pi["stop_months"] is not None}
        )
    return curves


def _seed_entry(v: dict[str, Any], info: dict[str, Any], ctx: tuple[Any, ...]) -> dict[str, Any]:
    all_v, by_id, cov, ranges, as_of = ctx
    alike, ce = find_look_alikes(v, all_v, as_of), cov.get(v["id"], {})
    entry = _base_entry(v, info, ctx)
    age_r = round(entry["age_months"])
    entry["what"], entry["place"] = v["what"], place(v)
    entry["seed_date_words"], entry["seed_usd_m"] = in_words(info["seed_date"]), info["seed_usd_m"]
    entry["age_words"] = f"{age_r} month{'' if age_r == 1 else 's'}"
    entry["is_ai"], entry["ai_reason"] = bool(ce.get("is_ai", False)), ce.get("reason", "")
    entry["ai_source_url"], entry["range"] = ce.get("source_url", ""), decide_range(v, cov, ranges, as_of)
    entry["look_alikes"], entry["peer_curves"] = alike, _peer_curves(alike, by_id, as_of)
    return entry


def _slider_data(ranges: dict[str, Any]) -> dict[str, Any]:
    cells = {k: [_cell_view(c, ranges["method"]) for c in row] for k, row in ranges["grid"].items()}
    note = (
        "Seed size is not used here because no size-based method passed the range check."
        if ranges["method"] == "average"
        else "Move the slider to see how the group range changes."
    )
    sz, ag = ranges["sizes_usd_m"], ranges["ages_months"]
    return {"sizes_usd_m": sz, "ages_months": ag, "note": note, "cells": cells}


def _method_data(trial: dict[str, Any]) -> dict[str, Any]:
    cb0 = trial["datasets"]["crunchbase2013"]["labelled"]["age_0"]
    ai0 = trial["datasets"]["ai_2021_2026"]["labelled"]["age_0"]
    rows = [
        {"id": m, "label": METHOD_LABELS[m], "cb": cb0["methods"][m], "ai": ai0["methods"][m]}
        for m in RANGE_ORDER
    ]
    ts = trial["trajectory_steps"]
    out = {"winner": trial["winner"], "winner_label": METHOD_LABELS[trial["winner"]]}
    out.update({"cb_n": cb0["n"], "cb_raises": cb0["raises"], "ai_n": ai0["n"], "ai_raises": ai0["raises"]})
    out.update({"rows": rows, "decisions": trial["decisions"]})
    out["steps_cb"], out["steps_ai"] = ts["crunchbase2013"], ts["ai_2021_2026"]
    return out


def build_site_data(
    histories: dict[str, Any],
    ranges: dict[str, Any],
    trial: dict[str, Any],
    coverage: dict[str, Any],
    record: dict[str, Any],
) -> dict[str, Any]:
    """Assemble the single JSON file read by the site."""
    as_of, all_v = histories["facts_as_of"], histories["ventures"]
    ctx = (all_v, {v["id"]: v for v in all_v}, {e["id"]: e for e in coverage["entries"]}, ranges, as_of)
    seeds, past_seeds, seed_ids = [], [], set()
    for v in all_v:
        if v["group"] != "seeded-2024-26":
            continue
        info = seed_summary(v, as_of)
        if info and info["age_months"] < 24.0 and not v["stopped_on"] and info["series_a_months"] is None:
            seeds.append(_seed_entry(v, info, ctx))
            seed_ids.add(v["id"])
        else:
            if info is None:
                reason = "No round labelled Seed"
            elif v["stopped_on"]:
                reason = "Closed or sold before two years"
            elif info["series_a_months"] is not None:
                reason = "Already raised a Series A"
            else:
                reason = "More than two years since its first Seed"
            p = {k: v[k] for k in ("id", "name", "status", "venture_histories_url")}
            past_seeds.append({**p, "reason": reason})
    seeds.sort(key=lambda s: as_day(s["seed_date"]), reverse=True)
    peers = [
        {**_base_entry(v, info, ctx, cap=48.0), "status": v["status"]}
        for v in sorted(all_v, key=lambda i: i["name"])
        if v["id"] not in seed_ids and (info := seed_summary(v, as_of)) is not None
    ]
    msa, entries = ranges["missing_series_a"], record["entries"]
    caution = (
        "Some Series A rounds never made the news, so the real rate may be higher "
        f"(only {msa['with_earlier_a']} of {msa['total_series_b_plus']} AI firms founded since 2021 "
        f"with a Series B or later show an earlier Series A, or {msa['share_pct']}%). "
        "It may also be lower for new seeds: in both files, the rate fell between the two test years."
    )
    any_checked = any(e["outcome"] is not None for e in entries)
    status = "Scored entries are listed below." if any_checked else "Nothing can be checked yet."
    hi_50 = any(
        not c["suppressed"] and c["group_size"] >= MIN_GROUP_SIZE and c["high_pct"] > 50
        for row in ranges["grid"].values()
        for c in row
    )
    out: dict[str, Any] = {"facts_as_of": in_words(as_of, long=True), "dataset_years": ranges["seed_years"]}
    out["dataset_credit"] = "AI Startup Funding Rounds 2021-2026, Fliar BI (2026), CC BY-NC 4.0"
    out["vh_commit"], out["startup_count"], out["scale_max"], out["caution"] = (
        histories["commit"][:7],
        len(all_v),
        100 if hi_50 else 50,
        caution,
    )
    out["method_winner"], out["method_label"] = ranges["method"], METHOD_LABELS[ranges["method"]]
    inds = sorted({s["industry"] for s in seeds})
    out["industries"], out["seeds"], out["past_seeds"] = inds, seeds, past_seeds
    out["compare_peers"], out["slider"] = peers, _slider_data(ranges)
    out["record"] = {"any_checked": any_checked, "status_text": status, "entries": entries}
    url = "https://github.com/spar473/venture-trajectories/issues"
    out["method"], out["issues_url"] = _method_data(trial), url
    return out
