"""Enforces module separation between outside funding data and Venture Histories facts."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEFT_SIDE = {"seeds", "methods", "score", "trial", "ranges"}
RIGHT_SIDE = {"histories", "match"}
LIGHT_MODULES = {"files", "dates", "histories", "check", "match", "record", "present", "build"}
HEAVY_LIBS = {"numpy", "pandas", "scipy", "sklearn"}


def _imported_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level > 0:
                if module:
                    found.add(f"trajectories.{module}")
                for alias in node.names:
                    found.add(f"trajectories.{alias.name}")
            elif module:
                found.add(module)
                for alias in node.names:
                    found.add(f"{module}.{alias.name}")
    return found


def _top_local(name: str) -> str | None:
    if name.startswith("trajectories."):
        return name.split(".")[1]
    return None


def test_left_and_right_sides_never_import_each_other() -> None:
    pkg = ROOT / "trajectories"
    for path in pkg.rglob("*.py"):
        rel = path.relative_to(pkg)
        owner = rel.parts[0].removesuffix(".py")
        imported = _imported_names(path)
        local = {m for name in imported if (m := _top_local(name))}
        if owner in LEFT_SIDE:
            bad = local & RIGHT_SIDE
            assert not bad, f"{rel} imports right-side module(s): {sorted(bad)}"
        if owner in RIGHT_SIDE:
            bad = local & LEFT_SIDE
            assert not bad, f"{rel} imports left-side module(s): {sorted(bad)}"


def test_light_modules_never_import_research_libraries() -> None:
    pkg = ROOT / "trajectories"
    for name in LIGHT_MODULES:
        path = pkg / f"{name}.py"
        if not path.exists():
            continue
        imported = {mod.split(".")[0] for mod in _imported_names(path)}
        bad = imported & HEAVY_LIBS
        assert not bad, f"{path.name} imports heavy library(s): {sorted(bad)}"


def test_boundary_parser_catches_absolute_from_import(tmp_path: Path) -> None:
    sample = tmp_path / "sample.py"
    sample.write_text("from trajectories import seeds\n", encoding="utf-8")
    imported = _imported_names(sample)
    assert "trajectories.seeds" in imported
