"""Tests for core file helpers, date helpers, budgets, privacy and plain wording."""

import ast
import io
import re
import subprocess
import tokenize
from datetime import date
from pathlib import Path

import pytest

from trajectories import dates, files

ROOT = Path(__file__).resolve().parent.parent
NOREPLY = "162388637+spar473@users.noreply.github.com"
TOP_LEVEL_LIMIT = 12
TRACKED_FILES_LIMIT = 130
PACKAGE_LINES_LIMIT = 2500
PACKAGE_RAW_LINES_LIMIT = 2700
SOURCE_FILE_LIMIT = 300
STYLESHEET_LIMIT = 260
ALLOWED_DOCS = {"METHOD.md", "DECISIONS.md", "DATA.md", "LEARN.md"}

# Stored with hyphens removed at check time so this file stays clean under the same scan.
BANNED_PARTS = [
    "lev-erage",
    "ro-bust",
    "seam-less",
    "compre-hensive",
    "pow-erful",
    "del-ve",
    "un-lock",
    "em-power",
    "in-sights",
    "jour-ney",
    "eco-system",
    "holis-tic",
]
BANNED_WORDS = [part.replace("-", "") for part in BANNED_PARTS]
BANNED_WORDS.extend(["cutting-edge", "state-of-the-art", "best-in-class", "ai-powered", "game-changing"])
TEXT_SUFFIXES = {".py", ".ts", ".tsx", ".css", ".md", ".yml", ".yaml", ".toml", ".html", ".json", ".mjs"}


def _tracked_files() -> list[Path]:
    out = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True)
    return [ROOT / line for line in out.splitlines() if line]


def _python_prose(text: str) -> str:
    parts: list[str] = []
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(node)
            if doc:
                parts.append(doc)
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.COMMENT:
            parts.append(tok.string)
    return "\n".join(parts)


def test_dates_precision_and_parsing() -> None:
    assert dates.precision("2026-02-11") == "day"
    assert dates.precision("2026-02") == "month"
    assert dates.precision("2026") == "year"
    assert dates.precision("2026-02-30") is None
    assert dates.precision(None) is None
    assert dates.as_day("2026") == date(2026, 7, 1)
    assert dates.as_day("2026-02") == date(2026, 2, 15)
    assert dates.as_day("2026-02-11") == date(2026, 2, 11)


def test_dates_arithmetic_and_words() -> None:
    assert dates.months_between(date(2026, 2, 11), date(2026, 12, 25)) == 10.4
    assert dates.add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert dates.add_months(date(2024, 1, 31), 1) == date(2024, 2, 29)
    assert dates.add_months(date(2026, 2, 11), 24) == date(2028, 2, 11)
    assert dates.in_words("2026-02-11") == "11 Feb 2026"
    assert dates.in_words("2026-02", long=True) == "February 2026"
    assert dates.in_words("2026") == "2026"
    assert dates.in_words(None) is None


def test_files_roundtrip_and_errors(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "sample.json"
    payload = {"name": "Matū", "values": [1, 2]}
    files.write_json(target, payload)
    assert files.read_json(target) == payload
    assert target.read_text(encoding="utf-8").endswith("\n")
    assert files.canonical_json({"b": 1, "a": 2}) == '{"a":2,"b":1}'
    assert len(files.sha256_file(target)) == 64

    with pytest.raises(files.BadFile, match="is missing"):
        files.read_json(tmp_path / "nope.json")

    broken = tmp_path / "broken.json"
    broken.write_text('{"a": 1,}', encoding="utf-8")
    with pytest.raises(files.BadFile, match="line 1"):
        files.read_json(broken)


def test_repository_budgets() -> None:
    tracked = _tracked_files()
    tracked_top = {top for p in tracked if not (top := p.relative_to(ROOT).parts[0]).startswith(".")}
    assert len(tracked_top) <= TOP_LEVEL_LIMIT, sorted(tracked_top)
    assert len(tracked) <= TRACKED_FILES_LIMIT, f"{len(tracked)} tracked files"

    pkg_lines = 0
    pkg_raw_lines = 0
    for path in (ROOT / "trajectories").rglob("*.py"):
        lines = path.read_text(encoding="utf-8").splitlines()
        assert len(lines) <= SOURCE_FILE_LIMIT, f"{path.relative_to(ROOT)}: {len(lines)} lines"
        pkg_raw_lines += len(lines)
        pkg_lines += sum(1 for line in lines if line.strip())
    assert pkg_lines <= PACKAGE_LINES_LIMIT, f"trajectories package has {pkg_lines} non-blank lines"
    assert pkg_raw_lines <= PACKAGE_RAW_LINES_LIMIT, f"trajectories package has {pkg_raw_lines} raw lines"

    for path in tracked:
        if path.suffix in {".py", ".ts", ".tsx", ".css"}:
            lines = path.read_text(encoding="utf-8").splitlines()
            assert len(lines) <= SOURCE_FILE_LIMIT, f"{path.relative_to(ROOT)}: {len(lines)} lines"

    styles = ROOT / "site" / "src" / "styles.css"
    if styles.exists():
        assert len(styles.read_text(encoding="utf-8").splitlines()) <= STYLESHEET_LIMIT

    docs_dir = ROOT / "docs"
    if docs_dir.exists():
        md_files = {p.name for p in docs_dir.glob("*.md")}
        assert md_files <= ALLOWED_DOCS, f"unexpected docs: {sorted(md_files - ALLOWED_DOCS)}"


def test_no_private_data_or_raw_files_tracked() -> None:
    email_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    win_users = "[A-Za-z]:[/\\\\]" + "Users" + "[/\\\\]"
    mac_users = "/" + "Users" + "/[^\\s/]+/"
    lin_home = "/" + "home" + "/[^\\s/]+/"
    local_path_re = re.compile(rf"(?:{win_users}|{mac_users}|{lin_home})")
    for path in _tracked_files():
        rel = path.relative_to(ROOT).as_posix()
        assert not rel.startswith("local/"), f"local file tracked: {rel}"
        assert path.suffix != ".csv", f"raw CSV tracked: {rel}"
        # Source links in a Venture Histories copy can contain "/home/", so those copies are left out.
        copies = {"data/histories.json", "tests/reference/histories.json"}
        if path.suffix not in TEXT_SUFFIXES or rel in {"site/package-lock.json", *copies}:
            continue
        text = path.read_text(encoding="utf-8")
        assert not local_path_re.search(text), f"local path in {rel}"
        for email in email_re.findall(text):
            assert email == NOREPLY, f"unexpected email in {rel}: {email}"


def test_plain_wording_in_docs_and_code() -> None:
    em_dash = "\u2014"
    skip = {
        "LICENSE",
        "LICENSE-DATA",
        "site/package-lock.json",
        "data/histories.json",
        "tests/test_foundation.py",
    }
    for path in _tracked_files():
        rel = path.relative_to(ROOT).as_posix()
        if rel in skip or path.suffix not in {".md", ".py", ".ts", ".tsx", ".css", ".html"}:
            continue
        text = path.read_text(encoding="utf-8")
        assert em_dash not in text, f"em dash found in {rel}"
        prose = _python_prose(text) if path.suffix == ".py" else text
        if path.suffix in {".md", ".py"}:
            cleaned = re.sub(r"!\[", "[", prose) if path.suffix == ".md" else prose
            assert "!" not in cleaned, f"exclamation mark found in {rel}"
            low = prose.lower()
            for word in BANNED_WORDS:
                assert not re.search(rf"\b{re.escape(word)}\b", low), f"banned word '{word}' in {rel}"
