"""Tests importing Venture Histories facts from a small invented git repository."""

import json
import subprocess
from pathlib import Path

import pytest

from trajectories.histories import build_snapshot, import_commit


def _make_mini_vh_repo(repo_dir: Path) -> str:
    data = repo_dir / "data"
    (data / "ventures").mkdir(parents=True)
    (data / "facts_as_of.json").write_text(json.dumps({"facts_as_of": "2026-12-25"}), encoding="utf-8")
    (data / "industries.json").write_text(json.dumps(["Software"]), encoding="utf-8")
    (data / "collection.json").write_text(
        json.dumps(
            {
                "groups": [{"id": "seeded-2024-26", "name": "NZ seed rounds, 2024 to 2026"}],
                "venture_order": ["acme"],
            }
        ),
        encoding="utf-8",
    )
    (data / "sources.json").write_text(
        json.dumps(
            {
                "s1": {
                    "id": "s1",
                    "url": "https://example.org/acme-seed",
                    "title": "Acme raises seed",
                    "publisher": "Example News",
                    "published": "2026-03-01",
                    "retrieved": "2026-12-25",
                    "access": "page read",
                    "supports": ["Acme: seed"],
                },
                "unused": {
                    "id": "unused",
                    "url": "https://example.org/unused",
                    "title": "Unused",
                    "publisher": "Example News",
                    "published": "2026-01-01",
                    "retrieved": "2026-12-25",
                    "access": "page read",
                    "supports": [],
                },
            }
        ),
        encoding="utf-8",
    )
    (data / "ventures" / "acme.json").write_text(
        json.dumps(
            {
                "id": "acme",
                "name": "Acme",
                "country": "NZ",
                "city": "Auckland",
                "founded": 2024,
                "founded_sources": ["s1"],
                "group": "seeded-2024-26",
                "what": "Makes test widgets.",
                "industry": "Software",
                "status": "Active",
                "early_rounds_missing": False,
                "total_is_minimum": False,
                "stopped_on": None,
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
                        "human_checked": False,
                    }
                ],
                "events": [],
            }
        ),
        encoding="utf-8",
    )
    env = {
        "GIT_AUTHOR_NAME": "spar473",
        "GIT_AUTHOR_EMAIL": "162388637+spar473@users.noreply.github.com",
        "GIT_COMMITTER_NAME": "spar473",
        "GIT_COMMITTER_EMAIL": "162388637+spar473@users.noreply.github.com",
    }
    subprocess.run(["git", "init", "-b", "main"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "add", "."], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "Add invented data"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
        env={**subprocess.os.environ, **env},
    )
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_dir, text=True).strip()


def test_import_commit_is_deterministic_and_links_vh(tmp_path: Path) -> None:
    repo = tmp_path / "vh"
    commit = _make_mini_vh_repo(repo)
    first = tmp_path / "out1.json"
    second = tmp_path / "out2.json"

    import_commit(commit, repo, first)
    import_commit(commit, repo, second)

    assert first.read_bytes() == second.read_bytes()
    snapshot = json.loads(first.read_text(encoding="utf-8"))
    assert snapshot["commit"] == commit
    assert snapshot["source_repo"] == "https://github.com/spar473/venture-histories"
    assert str(repo) not in first.read_text(encoding="utf-8")
    assert snapshot["ventures"][0]["venture_histories_url"] == (
        "https://spar473.github.io/venture-histories/#/venture/acme"
    )
    assert list(snapshot["sources"]) == ["s1"]


def test_build_snapshot_rejects_short_commit() -> None:
    with pytest.raises(ValueError, match="40-character"):
        build_snapshot({}, "abc123")


def test_import_rejects_bad_commit_before_git(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="40-character"):
        import_commit("--help", tmp_path, tmp_path / "out.json")


def test_build_snapshot_rejects_missing_source() -> None:
    archive = {
        "data/collection.json": {"groups": [], "venture_order": ["acme"]},
        "data/facts_as_of.json": {"facts_as_of": "2026-12-25"},
        "data/industries.json": [],
        "data/sources.json": {},
        "data/ventures/acme.json": {
            "id": "acme",
            "founded_sources": ["missing-src"],
            "rounds": [],
            "events": [],
        },
    }
    with pytest.raises(ValueError, match="missing-src"):
        build_snapshot(archive, "a" * 40)
