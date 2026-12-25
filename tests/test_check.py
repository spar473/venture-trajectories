"""Tests schema validation and semantic checks on histories snapshots."""

import json
import shutil
from copy import deepcopy
from pathlib import Path

from trajectories.check import check_all, histories_problems

ROOT = Path(__file__).resolve().parent.parent


def _valid_snapshot() -> dict:
    return {
        "source_repo": "https://github.com/spar473/venture-histories",
        "commit": "a" * 40,
        "facts_as_of": "2026-12-25",
        "groups": [{"id": "seeded-2024-26", "name": "NZ seed rounds, 2024 to 2026"}],
        "industries": ["Software"],
        "sources": {
            "s1": {
                "id": "s1",
                "url": "https://example.org/post",
                "title": "Round announced",
                "publisher": "Example",
                "published": "2026-03-01",
                "retrieved": "2026-12-25",
                "access": "page read",
            }
        },
        "ventures": [
            {
                "id": "acme",
                "name": "Acme",
                "country": "NZ",
                "city": "Auckland",
                "founded": 2024,
                "founded_sources": ["s1"],
                "group": "seeded-2024-26",
                "what": "Builds test tools.",
                "industry": "Software",
                "status": "Active",
                "early_rounds_missing": False,
                "total_is_minimum": False,
                "stopped_on": None,
                "venture_histories_url": "https://spar473.github.io/venture-histories/#/venture/acme",
                "rounds": [
                    {
                        "id": "acme-r1",
                        "date": "2026-03-01",
                        "date_precision": "day",
                        "label": "Seed",
                        "amount_m": 2.0,
                        "currency": "USD",
                        "usd_m": 2.0,
                        "usd_basis": "stated",
                        "lead": "Example VC",
                        "counts_in_total": True,
                        "sources": ["s1"],
                    }
                ],
                "events": [],
            }
        ],
    }


def _copy_schema(tmp_path: Path) -> None:
    (tmp_path / "schema").mkdir(parents=True)
    shutil.copy2(ROOT / "schema" / "histories.schema.json", tmp_path / "schema" / "histories.schema.json")
    (tmp_path / "data").mkdir(parents=True)


def test_valid_snapshot_passes(tmp_path: Path) -> None:
    _copy_schema(tmp_path)
    (tmp_path / "data" / "histories.json").write_text(json.dumps(_valid_snapshot()), encoding="utf-8")
    assert check_all(tmp_path) == []


def test_schema_catches_bad_commit(tmp_path: Path) -> None:
    _copy_schema(tmp_path)
    bad = _valid_snapshot()
    bad["commit"] = "not-a-sha"
    (tmp_path / "data" / "histories.json").write_text(json.dumps(bad), encoding="utf-8")
    found = check_all(tmp_path)
    assert any("commit" in msg for msg in found)


def test_semantic_checks_catch_missing_source_and_future_date() -> None:
    bad = deepcopy(_valid_snapshot())
    bad["ventures"][0]["rounds"][0]["sources"] = ["missing"]
    bad["ventures"][0]["rounds"][0]["date"] = "2027-01-01"
    bad["ventures"][0]["founded_sources"] = ["nope"]
    bad["ventures"][0]["events"] = [
        {
            "id": "acme-e1",
            "date": None,
            "date_precision": "day",
            "types": ["news"],
            "text": "x",
            "sources": [],
        }
    ]
    bad["ventures"][0]["rounds"][0]["usd_basis"] = None
    bad["sources"]["s1"]["retrieved"] = "2026-02-30"
    found = histories_problems(bad)
    assert any("missing source 'missing'" in msg for msg in found)
    assert any("missing founded source 'nope'" in msg for msg in found)
    assert any("after 2026-12-25" in msg for msg in found)
    assert any("null date needs 'unknown'" in msg for msg in found)
    assert any("usd_m and usd_basis" in msg for msg in found)
    assert any("not a valid day" in msg for msg in found)
