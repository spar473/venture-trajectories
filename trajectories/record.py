"""Appends dated ranges to data/record.json with a SHA-256 hash chain; never alters old entries.

Run: python -m trajectories.record
"""

import sys
from datetime import date
from pathlib import Path
from typing import Any

from .dates import add_months, as_day
from .files import ROOT, canonical_json, read_json, sha256_text, write_json
from .match import seed_summary
from .present import decide_range

RECORD_PATH = ROOT / "data" / "record.json"
GENESIS = "0" * 64
IMMUTABLE_KEYS = (
    "id",
    "venture_id",
    "recorded_on",
    "facts_as_of",
    "check_after",
    "seed_date",
    "seed_usd_m",
    "age_months",
    "method",
    "group_size",
    "low_pct",
    "high_pct",
    "text",
)


def entry_hash(entry: dict[str, Any], prev_hash: str) -> str:
    """Compute SHA-256 over prev_hash and canonical immutable forecast fields."""
    payload = {key: entry[key] for key in IMMUTABLE_KEYS}
    return sha256_text(prev_hash + canonical_json(payload))


def record_problems(record: dict[str, Any]) -> list[str]:
    """Verify hash-chain links and unique ids inside record.json."""
    out: list[str] = []
    prev, seen = GENESIS, set()
    for entry in record.get("entries", []):
        eid = entry["id"]
        if eid in seen:
            out.append(f"record.json: duplicate id '{eid}'.")
        seen.add(eid)
        if entry["prev_hash"] != prev:
            out.append(f"record.json: '{eid}' has broken prev_hash link.")
        expected = entry_hash(entry, entry["prev_hash"])
        if entry["entry_hash"] != expected:
            out.append(f"record.json: '{eid}' was modified (hash mismatch).")
        prev = entry["entry_hash"]
    return out


def record_sync_problems(root: Path = ROOT) -> list[str]:
    """Fail if any range shown today differs from that venture's latest saved entry."""
    histories, ranges = read_json(root / "data/histories.json"), read_json(root / "data/ranges.json")
    cov = {e["id"]: e for e in read_json(root / "data/coverage.json")["entries"]}
    latest = {e["venture_id"]: e for e in read_json(root / "data/record.json")["entries"]}
    as_of, out = histories["facts_as_of"], []
    for v in histories["ventures"]:
        if v["group"] != "seeded-2024-26":
            continue
        d = decide_range(v, cov, ranges, as_of)
        if not d["shown"]:
            continue
        saved = latest.get(v["id"])
        if saved is None:
            out.append(f"record.json: '{v['id']}' shows a range today but is missing from record.json.")
        elif (
            saved["low_pct"],
            saved["high_pct"],
            saved["group_size"],
            saved["method"],
            saved["text"],
        ) != (d["low_pct"], d["high_pct"], d["group_size"], ranges["method"], d["text"]):
            out.append(f"record.json: '{v['id']}' latest saved range differs from today's shown range.")
    return out


def append_current(root: Path = ROOT, *, recorded_on: str | None = None) -> int:
    """Append newly shown ranges for each venture's own facts date without touching existing entries."""
    histories, ranges = read_json(root / "data/histories.json"), read_json(root / "data/ranges.json")
    cov = {e["id"]: e for e in read_json(root / "data/coverage.json")["entries"]}
    path = root / "data/record.json"
    entries: list[dict[str, Any]] = (read_json(path) if path.exists() else {"entries": []})["entries"]
    existing = {(e["venture_id"], e["facts_as_of"]) for e in entries}
    prev = entries[-1]["entry_hash"] if entries else GENESIS
    default_as_of, saved_on, added = histories["facts_as_of"], recorded_on or date.today().isoformat(), 0
    for v in histories["ventures"]:
        as_of = v.get("facts_as_of", default_as_of)
        if v["group"] != "seeded-2024-26" or (v["id"], as_of) in existing:
            continue
        decision, info = decide_range(v, cov, ranges, as_of), seed_summary(v, as_of)
        if not decision["shown"] or info is None:
            continue
        entry = {
            "id": f"{v['id']}-{as_of}",
            "venture_id": v["id"],
            "venture_name": v["name"],
            "recorded_on": saved_on,
            "facts_as_of": as_of,
            "check_after": add_months(as_day(info["seed_date"]), 24).isoformat(),
            "seed_date": info["seed_date"],
            "seed_usd_m": info["seed_usd_m"],
            "age_months": round(float(info["age_months"]), 1),
            "method": ranges["method"],
            "group_size": decision["group_size"],
            "low_pct": decision["low_pct"],
            "high_pct": decision["high_pct"],
            "text": decision["text"],
            "outcome": None,
            "checked_on": None,
            "prev_hash": prev,
        }
        entry["entry_hash"] = entry_hash(entry, prev)
        prev = entry["entry_hash"]
        entries.append(entry)
        added += 1
    write_json(path, {"entries": entries})
    return added


def main() -> int:
    added = append_current()
    print(f"Record updated: {added} new entr{'y' if added == 1 else 'ies'} added.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
