"""Imports venture facts from Venture Histories at one fixed git commit into data/histories.json.

Run: python -m trajectories.histories --commit <sha> [--source-dir <path>]
"""

import argparse
import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Any

from .files import ROOT, write_json

DEFAULT_REPO = "https://github.com/spar473/venture-histories"
SITE_BASE = "https://spar473.github.io/venture-histories/#/venture/"
OUTPUT = ROOT / "data" / "histories.json"
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
VENTURE_FIELDS = (
    "id",
    "name",
    "country",
    "city",
    "place",
    "founded",
    "founded_sources",
    "group",
    "what",
    "industry",
    "status",
    "facts_as_of",
    "early_rounds_missing",
    "total_is_minimum",
    "stopped_on",
)
ROUND_FIELDS = (
    "id",
    "date",
    "date_precision",
    "label",
    "amount_m",
    "currency",
    "usd_m",
    "usd_basis",
    "lead",
    "counts_in_total",
    "sources",
)
EVENT_FIELDS = ("id", "date", "date_precision", "types", "text", "sources")
SOURCE_FIELDS = ("id", "url", "title", "publisher", "published", "retrieved", "access")


def _validate_commit(commit: str) -> None:
    if not COMMIT_RE.fullmatch(commit):
        raise ValueError(f"Commit must be a full 40-character lowercase SHA, got '{commit}'.")


def _read_archive(source_dir: Path, commit: str) -> dict[str, Any]:
    """Read data/ JSON files from a git repository at exactly the given commit."""
    _validate_commit(commit)
    if not source_dir.exists():
        raise ValueError(f"Source directory '{source_dir}' does not exist. Pass a valid --source-dir.")
    try:
        raw = subprocess.check_output(
            ["git", "-C", str(source_dir), "archive", "--format=tar", commit, "data"],
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"Could not read commit {commit[:7]} from source repo: {detail}") from None
    loaded: dict[str, Any] = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
        for member in archive.getmembers():
            if member.isfile() and member.name.endswith(".json"):
                handle = archive.extractfile(member)
                if handle is None:
                    continue
                try:
                    loaded[member.name] = json.loads(handle.read().decode("utf-8"))
                except json.JSONDecodeError as error:
                    raise ValueError(f"{member.name} is not valid JSON: {error.msg}.") from None
    return loaded


def _require(archive: dict[str, Any], key: str) -> Any:
    if key not in archive:
        raise ValueError(f"Archive is missing '{key}'. Check the Venture Histories commit.")
    return archive[key]


def _pick(mapping: dict[str, Any], fields: tuple[str, ...]) -> dict[str, Any]:
    return {key: mapping[key] for key in fields if key in mapping}


def _extract_venture(raw: dict[str, Any]) -> dict[str, Any]:
    entry = _pick(raw, VENTURE_FIELDS)
    entry["venture_histories_url"] = f"{SITE_BASE}{raw['id']}"
    entry["rounds"] = [_pick(r, ROUND_FIELDS) for r in raw["rounds"]]
    entry["events"] = [_pick(e, EVENT_FIELDS) for e in raw["events"]]
    return entry


def build_snapshot(
    archive: dict[str, Any],
    commit: str,
    repo_url: str = DEFAULT_REPO,
) -> dict[str, Any]:
    """Turn raw Venture Histories archive JSON files into our normalized histories snapshot."""
    _validate_commit(commit)
    collection = _require(archive, "data/collection.json")
    facts_as_of = _require(archive, "data/facts_as_of.json")["facts_as_of"]
    industries = _require(archive, "data/industries.json")
    raw_sources = _require(archive, "data/sources.json")

    ventures = []
    used_sources: set[str] = set()
    for vid in collection["venture_order"]:
        raw_venture = _require(archive, f"data/ventures/{vid}.json")
        ventures.append(_extract_venture(raw_venture))
        used_sources.update(raw_venture.get("founded_sources", []))
        for fact in raw_venture["rounds"] + raw_venture["events"]:
            used_sources.update(fact.get("sources", []))

    missing = sorted(sid for sid in used_sources if sid not in raw_sources)
    if missing:
        raise ValueError(f"Referenced source ids missing from sources.json: {', '.join(missing)}.")
    sources = {sid: _pick(raw_sources[sid], SOURCE_FIELDS) for sid in sorted(used_sources)}
    return {
        "source_repo": repo_url.rstrip("/").removesuffix(".git"),
        "commit": commit,
        "facts_as_of": facts_as_of,
        "groups": collection["groups"],
        "industries": industries,
        "ventures": ventures,
        "sources": sources,
    }


def import_commit(
    commit: str,
    source_dir: Path,
    output_path: Path = OUTPUT,
    repo_url: str = DEFAULT_REPO,
) -> dict[str, Any]:
    """Import Venture Histories from source_dir at commit and write output_path."""
    archive = _read_archive(source_dir, commit)
    snapshot = build_snapshot(archive, commit, repo_url=repo_url)
    write_json(output_path, snapshot)
    return snapshot


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import Venture Histories facts at one commit.")
    parser.add_argument("--commit", required=True, help="Full 40-character commit SHA.")
    parser.add_argument(
        "--source-dir",
        type=Path,
        required=True,
        help="Path to a local Venture Histories git checkout (never stored in output).",
    )
    parser.add_argument("--repo", default=DEFAULT_REPO, help="Public repository URL to record.")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="Destination JSON file.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    snapshot = import_commit(args.commit, args.source_dir, args.output, repo_url=args.repo)
    print(
        f"Imported {len(snapshot['ventures'])} ventures and {len(snapshot['sources'])} sources "
        f"at commit {snapshot['commit'][:7]} -> {args.output.name}"
    )
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
