"""Runs every check that a pull request must pass, stopping at the first failure.

Run: python run_checks.py
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NPM = shutil.which("npm") or "npm"


def steps(root: Path = ROOT) -> list[tuple[str, list[str], Path]]:
    """Build the ordered list of checks for the current repository contents."""
    planned: list[tuple[str, list[str], Path]] = [
        ("Lint", [sys.executable, "-m", "ruff", "check", "."], root),
        ("Format", [sys.executable, "-m", "ruff", "format", "--check", "."], root),
        ("Data check", [sys.executable, "-m", "trajectories.check"], root),
        ("Python tests", [sys.executable, "-m", "pytest", "-q"], root),
    ]
    if (root / "site" / "package.json").exists():
        site_dir = root / "site"
        planned.extend(
            [
                ("Build site data", [sys.executable, "-m", "trajectories.build"], root),
                ("Type check", [NPM, "run", "--silent", "typecheck"], site_dir),
                ("Site tests", [NPM, "run", "--silent", "test"], site_dir),
                ("Build site", [NPM, "run", "--silent", "build"], site_dir),
            ]
        )
    return planned


def main() -> int:
    run_steps = steps()
    for name, command, folder in run_steps:
        print(f"\n== {name}", flush=True)
        if subprocess.run(command, cwd=folder).returncode:
            print(f"\nFAILED: {name}")
            return 1
    print("\nPASSED: " + ", ".join(name for name, *_ in run_steps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
