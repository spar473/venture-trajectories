"""Checks teaching notebooks for structure, plain wording, privacy and clean execution."""

import re
from pathlib import Path

import nbclient
import nbformat

ROOT = Path(__file__).resolve().parent.parent
NOTEBOOKS_DIR = ROOT / "notebooks"
EXPECTED = (
    "01_rates_and_ranges.ipynb",
    "02_pulling_small_groups.ipynb",
    "03_scoring_fairly.ipynb",
    "04_the_flow_model.ipynb",
    "05_our_own_model.ipynb",
    "06_checking_ranges.ipynb",
)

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
BANNED_WORDS = [part.replace("-", "") for part in BANNED_PARTS] + [
    "cutting-edge",
    "state-of-the-art",
    "best-in-class",
    "ai-powered",
    "game-changing",
]
NOREPLY = "162388637+spar473@users.noreply.github.com"


def test_notebooks_structure_wording_and_privacy() -> None:
    found = sorted(p.name for p in NOTEBOOKS_DIR.glob("*.ipynb"))
    assert tuple(found) == EXPECTED
    em_dash = "\u2014"
    email_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    win_users = "[A-Za-z]:[/\\\\]" + "Users" + "[/\\\\]"
    mac_users = "/" + "Users" + "/[^\\s/]+/"
    lin_home = "/" + "home" + "/[^\\s/]+/"
    local_path_re = re.compile(rf"(?:{win_users}|{mac_users}|{lin_home})")

    for name in EXPECTED:
        nb = nbformat.read(NOTEBOOKS_DIR / name, as_version=4)
        md_all = "\n".join(c.source for c in nb.cells if c.cell_type == "markdown")
        assert "<details>" in md_all and "<summary>" in md_all, f"{name} lacks folded answer"
        assert em_dash not in md_all, f"em dash in {name}"
        assert "!" not in re.sub(r"!\[", "[", md_all), f"exclamation mark in {name}"
        for cell in nb.cells:
            src = cell.source
            assert "local/raw" not in src, f"raw file path in {name}"
            assert not local_path_re.search(src), f"local path in {name}"
            assert em_dash not in src, f"em dash in {name}"
            for email in email_re.findall(src):
                assert email == NOREPLY, f"unexpected email {email} in {name}"
            if cell.cell_type == "markdown":
                low = src.lower()
                for word in BANNED_WORDS:
                    assert not re.search(rf"\b{re.escape(word)}\b", low), f"banned '{word}' in {name}"


def test_notebooks_execute_cleanly_without_raw_files() -> None:
    for name in EXPECTED:
        nb = nbformat.read(NOTEBOOKS_DIR / name, as_version=4)
        client = nbclient.NotebookClient(nb, timeout=60, kernel_name="python3")
        client.execute(cwd=str(NOTEBOOKS_DIR))
