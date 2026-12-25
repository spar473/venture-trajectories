"""Reads and writes UTF-8 JSON files deterministically and computes file fingerprints."""

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


class BadFile(Exception):
    """A data file is missing or cannot be read as valid JSON."""


def read_json(path: str | Path) -> Any:
    """Read a UTF-8 JSON file, raising a plain error if missing or malformed."""
    file_path = Path(path)
    try:
        return json.loads(file_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BadFile(f"{file_path.name} is missing. Check the path and try again.") from None
    except json.JSONDecodeError as error:
        raise BadFile(
            f"{file_path.name}, line {error.lineno}: {error.msg}. Check commas and quotes nearby."
        ) from None


def write_json(path: str | Path, value: Any, *, indent: int = 2) -> None:
    """Write UTF-8 JSON with Unix line endings for reproducible builds."""
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=indent) + "\n"
    file_path.write_text(text, encoding="utf-8", newline="\n")


def canonical_json(value: Any) -> str:
    """Serialize a JSON value with sorted keys and no extra whitespace."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(text: str) -> str:
    """Return the hex SHA-256 digest of a UTF-8 string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    """Return the hex SHA-256 digest of a file's bytes."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
