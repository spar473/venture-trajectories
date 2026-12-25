"""Validates tracked data files against their schemas and plain consistency rules.

Run: python -m trajectories.check
"""

import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from . import dates
from .files import ROOT, BadFile, read_json


def schema_problems(data_path: Path, schema_path: Path) -> list[str]:
    """Validate one JSON data file against a Draft 2020-12 JSON Schema."""
    validator = Draft202012Validator(read_json(schema_path))
    return [
        f"{data_path.name}: "
        f"{' > '.join(map(str, e.absolute_path)) + ': ' if e.absolute_path else ''}{e.message}"
        for e in validator.iter_errors(read_json(data_path))
    ]


def _later(left: str, right: str) -> bool:
    span = min(len(left), len(right))
    return left[:span] > right[:span]


def _check_date(fact: dict[str, Any], limit: str) -> list[str]:
    when, prec, fid = fact["date"], fact["date_precision"], fact["id"]
    if when is None:
        return [] if prec == "unknown" else [f"histories.json: {fid}: null date needs 'unknown'."]
    if prec == "unknown":
        return [f"histories.json: {fid}: date '{when}' cannot have precision 'unknown'."]
    if dates.precision(when) != prec:
        return [f"histories.json: {fid}: bad date '{when}' ({prec})."]
    return [f"histories.json: {fid}: date '{when}' is after {limit}."] if _later(when, limit) else []


def _missing_sources(prefix: str, ids: list[str], sources: dict[str, Any], kind: str = "source") -> list[str]:
    return [f"histories.json: {prefix}: missing {kind} '{s}'." for s in ids if s not in sources]


def _check_venture(
    v: dict[str, Any], groups: set[str], industries: set[str], sources: dict[str, Any], limit: str
) -> list[str]:
    vid, out = v["id"], []
    if v["group"] not in groups:
        out.append(f"histories.json: {vid}: unknown group '{v['group']}'.")
    if v["industry"] not in industries:
        out.append(f"histories.json: {vid}: unknown industry '{v['industry']}'.")
    if not v["venture_histories_url"].endswith(f"#/venture/{vid}"):
        out.append(f"histories.json: {vid}: venture_histories_url must end with #/venture/{vid}.")
    out.extend(_missing_sources(vid, v["founded_sources"], sources, "founded source"))
    stop = v["stopped_on"]
    if stop is not None and (dates.precision(stop) is None or _later(stop, limit)):
        out.append(f"histories.json: {vid}: invalid stopped_on '{stop}'.")
    round_days = []
    for rnd in v["rounds"]:
        out.extend(_missing_sources(rnd["id"], rnd["sources"], sources))
        out.extend(_check_date(rnd, limit))
        if (rnd["amount_m"] is None) != (rnd["currency"] is None):
            out.append(f"histories.json: {rnd['id']}: amount_m and currency must match nullness.")
        if (rnd["usd_m"] is None) != (rnd["usd_basis"] is None):
            out.append(f"histories.json: {rnd['id']}: usd_m and usd_basis must match nullness.")
        if rnd["date"] and dates.precision(rnd["date"]) is not None:
            round_days.append(dates.as_day(rnd["date"]))
    for event in v["events"]:
        out.extend(_missing_sources(event["id"], event["sources"], sources))
        out.extend(_check_date(event, limit))
    if round_days != sorted(round_days):
        out.append(f"histories.json: {vid}: rounds are out of date order.")
    return out


def histories_problems(snapshot: dict[str, Any]) -> list[str]:
    """Check internal links, dates and ordering inside histories.json."""
    as_of = snapshot["facts_as_of"]
    if dates.precision(as_of) != "day":
        return [f"histories.json: facts_as_of '{as_of}' is not a valid day."]
    group_ids = [item["id"] for item in snapshot["groups"]]
    out = ["histories.json: duplicate group id."] if len(group_ids) != len(set(group_ids)) else []
    groups, industries, sources = set(group_ids), set(snapshot["industries"]), snapshot["sources"]
    latest, seen_v, seen_f = as_of, set(), set()
    for v in snapshot["ventures"]:
        vid = v["id"]
        if vid in seen_v:
            out.append(f"histories.json: venture id '{vid}' appears twice.")
        seen_v.add(vid)
        for fact in v["rounds"] + v["events"]:
            if fact["id"] in seen_f:
                out.append(f"histories.json: fact id '{fact['id']}' appears twice.")
            seen_f.add(fact["id"])
        limit = v.get("facts_as_of", as_of)
        if dates.precision(limit) != "day":
            out.append(f"histories.json: {vid}: facts_as_of '{limit}' is not a valid day.")
            continue
        latest = max(latest, limit)
        out.extend(_check_venture(v, groups, industries, sources, limit))
    for key, src in sources.items():
        if src["id"] != key:
            out.append(f"histories.json: source '{key}' has mismatched id '{src['id']}'.")
        if dates.precision(src["retrieved"]) != "day":
            out.append(f"histories.json: source '{key}': retrieved '{src['retrieved']}' is not a valid day.")
        elif _later(src["retrieved"], latest):
            out.append(f"histories.json: source '{key}': retrieved after {latest}.")
        if src["published"] is not None and dates.precision(src["published"]) is None:
            out.append(f"histories.json: source '{key}': published '{src['published']}' is invalid.")
    return out


def check_all(root: Path = ROOT) -> list[str]:
    """Return plain error sentences for every data file present in root/data."""
    data_dir, schema_dir = root / "data", root / "schema"
    if not data_dir.exists():
        return []
    found: list[str] = []
    for data_path in sorted(data_dir.glob("*.json")):
        schema_path = schema_dir / f"{data_path.stem}.schema.json"
        if not schema_path.exists():
            found.append(f"{data_path.name}: missing schema file schema/{schema_path.name}.")
            continue
        errors = schema_problems(data_path, schema_path)
        found.extend(errors)
        if not errors and data_path.name == "histories.json":
            found.extend(histories_problems(read_json(data_path)))
        if not errors and data_path.name == "record.json":
            from .record import record_problems

            found.extend(record_problems(read_json(data_path)))
    if not found and all(
        (data_dir / f"{n}.json").exists() for n in ("histories", "ranges", "coverage", "record")
    ):
        from .record import record_sync_problems

        found.extend(record_sync_problems(root))
    return found


def main(root: Path = ROOT) -> int:
    try:
        found = check_all(root)
    except BadFile as error:
        print(f"PROBLEM {error}")
        return 1
    if found:
        print("\n".join(f"PROBLEM {line}" for line in found))
        print(f"Data check: {len(found)} problem{'' if len(found) == 1 else 's'}.")
        return 1
    count = len(list((root / "data").glob("*.json"))) if (root / "data").exists() else 0
    print(f"Data check: {count} data file{'' if count == 1 else 's'}. No problems.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
