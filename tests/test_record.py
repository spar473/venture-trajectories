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
    for name in ("histories", "ranges", "coverage"):
        shutil.copy2(ROOT / "data" / f"{name}.json", tmp_path / "data" / f"{name}.json")
        shutil.copy2(ROOT / "schema" / f"{name}.schema.json", tmp_path / "schema" / f"{name}.schema.json")
    shutil.copy2(ROOT / "schema" / "record.schema.json", tmp_path / "schema" / "record.schema.json")


def test_record_append_is_idempotent_and_detects_tampering(tmp_path: Path) -> None:
    _stage_root(tmp_path)
    added = append_current(tmp_path)
    assert added == 4
    assert append_current(tmp_path) == 0
    assert check_all(tmp_path) == []

    path = tmp_path / "data" / "record.json"
    record = read_json(path)
    # Updating outcome later does not break the immutable forecast hash.
    scored = deepcopy(record)
    scored["entries"][0]["outcome"] = "raised_series_a"
    scored["entries"][0]["checked_on"] = "2028-03-01"
    assert record_problems(scored) == []

    # Mutating any immutable field MUST fail check_all.
    tampered = deepcopy(record)
    tampered["entries"][0]["high_pct"] = 95
    write_json(path, tampered)
    errors = check_all(tmp_path)
    assert any("hash mismatch" in msg for msg in errors)
