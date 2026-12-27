"""Tests append-only hash-chain verification and idempotent recording in record.json."""

import shutil
from copy import deepcopy
from pathlib import Path

from trajectories.check import check_all
from trajectories.files import read_json, write_json
from trajectories.record import append_current, record_problems

ROOT = Path(__file__).resolve().parent.parent


def _stage_root(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "schema").mkdir()
    reference = ROOT / "tests" / "reference"
    for name, folder in (("histories", reference), ("ranges", ROOT / "data"), ("coverage", reference)):
        shutil.copy2(folder / f"{name}.json", tmp_path / "data" / f"{name}.json")
        shutil.copy2(ROOT / "schema" / f"{name}.schema.json", tmp_path / "schema" / f"{name}.schema.json")
    shutil.copy2(ROOT / "schema" / "record.schema.json", tmp_path / "schema" / "record.schema.json")


def test_record_append_is_idempotent_and_detects_tampering(tmp_path: Path) -> None:
    _stage_root(tmp_path)
    added = append_current(tmp_path, recorded_on="2026-12-26")
    assert added == 5
    assert append_current(tmp_path, recorded_on="2026-12-26") == 0
    assert check_all(tmp_path) == []

    path = tmp_path / "data" / "record.json"
    record = read_json(path)
    assert record["entries"][0]["recorded_on"] == "2026-12-26"
    assert record["entries"][0]["facts_as_of"] == "2026-12-25"
    # Updating outcome later does not break the immutable forecast hash.
    scored = deepcopy(record)
    scored["entries"][0]["outcome"] = "raised_series_a"
    scored["entries"][0]["checked_on"] = "2028-03-01"
    assert record_problems(scored) == []

    # Mutating any immutable field (including facts_as_of) MUST fail check_all.
    tampered = deepcopy(record)
    tampered["entries"][0]["high_pct"] = 95
    write_json(path, tampered)
    errors = check_all(tmp_path)
    assert any("hash mismatch" in msg for msg in errors)

    tampered_as_of = deepcopy(record)
    tampered_as_of["entries"][0]["facts_as_of"] = "2026-12-24"
    write_json(path, tampered_as_of)
    assert any("hash mismatch" in msg for msg in check_all(tmp_path))


def test_record_sync_check_fails_when_shown_range_differs_or_missing(tmp_path: Path) -> None:
    _stage_root(tmp_path)
    append_current(tmp_path)
    assert check_all(tmp_path) == []

    # Change today's shown range in ranges.json without touching record.json.
    ranges_path = tmp_path / "data" / "ranges.json"
    ranges = read_json(ranges_path)
    for row in ranges["grid"].values():
        row[10]["high_pct"] = 25
    write_json(ranges_path, ranges)
    errors = check_all(tmp_path)
    assert any("contented" in msg and "differs from today's shown range" in msg for msg in errors)

    # Restore ranges.json, drop one shown venture from record.json (relink cleanly).
    shutil.copy2(ROOT / "data" / "ranges.json", ranges_path)
    record_path = tmp_path / "data" / "record.json"
    rec = read_json(record_path)
    rec["entries"] = [e for e in rec["entries"] if e["venture_id"] != "drumbeat"]
    from trajectories.record import GENESIS, entry_hash

    prev = GENESIS
    for e in rec["entries"]:
        e["prev_hash"] = prev
        e["entry_hash"] = entry_hash(e, prev)
        prev = e["entry_hash"]
    write_json(record_path, rec)
    errors = check_all(tmp_path)
    assert any("drumbeat" in msg and "missing from record.json" in msg for msg in errors)


def test_a_venture_with_its_own_facts_date_is_recorded_on_that_date(tmp_path: Path) -> None:
    _stage_root(tmp_path)
    path = tmp_path / "data" / "histories.json"
    histories = read_json(path)
    next(v for v in histories["ventures"] if v["id"] == "marloo")["facts_as_of"] = "2026-12-30"
    write_json(path, histories)
    append_current(tmp_path, recorded_on="2026-12-31")
    dates = {e["venture_id"]: e["facts_as_of"] for e in read_json(tmp_path / "data/record.json")["entries"]}
    assert dates["marloo"] == "2026-12-30" and dates["contented"] == "2026-12-25"
    assert check_all(tmp_path) == []
