"""Validates tracked data files against their schemas and plain consistency rules.

Run: python -m trajectories.check
"""

import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from . import dates
from .files import ROOT, BadFile, read_json


def _where(error: Any) -> str:
    path = " > ".join(str(part) for part in error.absolute_path)
    return f"{path}: " if path else ""


def schema_problems(data_path: Path, schema_path: Path) -> list[str]:
    """Validate one JSON data file against a Draft 2020-12 JSON Schema."""
    value = read_json(data_path)
    schema = read_json(schema_path)
    validator = Draft202012Validator(schema)
    return [f"{data_path.name}: {_where(err)}{err.message}" for err in validator.iter_errors(value)]


def _later(left: str, right: str) -> bool:
    span = min(len(left), len(right))
    return left[:span] > right[:span]


def _check_fact_date(fact: dict[str, Any], limit: str) -> list[str]:
    when = fact["date"]
    prec = fact["date_precision"]
    if when is None:
        return [] if prec == "unknown" else [f"histories.json: {fact['id']}: null date needs 'unknown'."]
    if prec == "unknown":
        return [f"histories.json: {fact['id']}: date '{when}' cannot have precision 'unknown'."]
    kind = dates.precision(when)
    if kind is None or kind != prec:
        return [f"histories.json: {fact['id']}: bad date '{when}' ({prec})."]
    if _later(when, limit):
        return [f"histories.json: {fact['id']}: date '{when}' is after {limit}."]
    return []


def _check_round_money(rnd: dict[str, Any]) -> list[str]:
    out: list[str] = []
    if (rnd["amount_m"] is None) != (rnd["currency"] is None):
        out.append(f"histories.json: {rnd['id']}: amount_m and currency must both be set or both null.")
    if (rnd["usd_m"] is None) != (rnd["usd_basis"] is None):
        out.append(f"histories.json: {rnd['id']}: usd_m and usd_basis must both be set or both null.")
    return out


def _check_sources(sources: dict[str, Any], latest: str) -> list[str]:
    out: list[str] = []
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


def _check_histories_venture(
    venture: dict[str, Any],
    groups: set[str],
    industries: set[str],
    sources: dict[str, Any],
    limit: str,
) -> list[str]:
    vid = venture["id"]
    out: list[str] = []
    if venture["group"] not in groups:
        out.append(f"histories.json: {vid}: unknown group '{venture['group']}'.")
    if venture["industry"] not in industries:
        out.append(f"histories.json: {vid}: unknown industry '{venture['industry']}'.")
    if not venture["venture_histories_url"].endswith(f"#/venture/{vid}"):
        out.append(f"histories.json: {vid}: venture_histories_url must end with #/venture/{vid}.")
    for sid in venture["founded_sources"]:
        if sid not in sources:
            out.append(f"histories.json: {vid}: missing founded source '{sid}'.")
    stop = venture["stopped_on"]
    if stop is not None and (dates.precision(stop) is None or _later(stop, limit)):
        out.append(f"histories.json: {vid}: invalid stopped_on '{stop}'.")
    round_days = []
    for rnd in venture["rounds"]:
        out.extend(
            f"histories.json: {rnd['id']}: missing source '{s}'." for s in rnd["sources"] if s not in sources
        )
        out.extend(_check_fact_date(rnd, limit))
        out.extend(_check_round_money(rnd))
        if rnd["date"] and dates.precision(rnd["date"]) is not None:
            round_days.append(dates.as_day(rnd["date"]))
    for event in venture["events"]:
        out.extend(
            f"histories.json: {event['id']}: missing source '{s}'."
            for s in event["sources"]
            if s not in sources
        )
        out.extend(_check_fact_date(event, limit))
    if round_days != sorted(round_days):
        out.append(f"histories.json: {vid}: rounds are out of date order.")
    return out


def histories_problems(snapshot: dict[str, Any]) -> list[str]:
    """Check internal links, dates and ordering inside histories.json."""
    out: list[str] = []
    as_of = snapshot["facts_as_of"]
    if dates.precision(as_of) != "day":
        return [f"histories.json: facts_as_of '{as_of}' is not a valid day."]
    group_ids = [item["id"] for item in snapshot["groups"]]
    if len(group_ids) != len(set(group_ids)):
        out.append("histories.json: duplicate group id.")
    groups, industries, sources = set(group_ids), set(snapshot["industries"]), snapshot["sources"]
    latest = as_of
    seen_ventures: set[str] = set()
    seen_facts: set[str] = set()
    for venture in snapshot["ventures"]:
        vid = venture["id"]
        if vid in seen_ventures:
            out.append(f"histories.json: venture id '{vid}' appears twice.")
        seen_ventures.add(vid)
        for fact in venture["rounds"] + venture["events"]:
            if fact["id"] in seen_facts:
                out.append(f"histories.json: fact id '{fact['id']}' appears twice.")
            seen_facts.add(fact["id"])
        limit = venture.get("facts_as_of", as_of)
        if dates.precision(limit) != "day":
            out.append(f"histories.json: {vid}: facts_as_of '{limit}' is not a valid day.")
            continue
        latest = max(latest, limit)
        out.extend(_check_histories_venture(venture, groups, industries, sources, limit))
    out.extend(_check_sources(sources, latest))
    return out


def check_all(root: Path = ROOT) -> list[str]:
    """Return plain error sentences for every data file present in root/data."""
    data_dir = root / "data"
    schema_dir = root / "schema"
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
    data_files = sorted((root / "data").glob("*.json")) if (root / "data").exists() else []
    print(f"Data check: {len(data_files)} data file{'' if len(data_files) == 1 else 's'}. No problems.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
