"""Checks all data files and writes site/src/generated/site.json.

Run: python -m trajectories.build
"""

import sys
from pathlib import Path

from . import check, present
from .files import ROOT, BadFile, read_json, write_json

OUTPUT = "site/src/generated/site.json"


def main(root: Path = ROOT) -> int:
    try:
        found = check.check_all(root)
    except BadFile as error:
        found = [str(error)]
    if found:
        print("\n".join(f"PROBLEM {line}" for line in found))
        print("Nothing was built. Fix the data files first.")
        return 1
    data_dir = root / "data"
    site_data = present.build_site_data(
        read_json(data_dir / "histories.json"),
        read_json(data_dir / "ranges.json"),
        read_json(data_dir / "trial.json"),
        read_json(data_dir / "coverage.json"),
        read_json(data_dir / "record.json"),
    )
    write_json(root / OUTPUT, site_data, indent=1)
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
