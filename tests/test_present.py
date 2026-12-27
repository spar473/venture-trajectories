"""Tests site.json assembly, fixed scale rules, Compare ages, slider privacy and build isolation."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from trajectories import build
from trajectories.files import read_json, write_json
from trajectories.present import build_site_data, format_range_words, place, ranges_overlap

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "tests" / "reference"


def _build(changing: Path) -> dict:
    """Build from the given Venture Histories files and the fixed ranges."""
    return build_site_data(
        read_json(changing / "histories.json"),
        read_json(ROOT / "data" / "ranges.json"),
        read_json(ROOT / "data" / "trial.json"),
        read_json(changing / "coverage.json"),
        read_json(changing / "record.json"),
    )


def _build_reference() -> dict:
    return _build(REFERENCE)


def test_reference_site_data_is_unchanged() -> None:
    """The site's own tests read this file, so it must be what the code makes today."""
    assert _build_reference() == read_json(REFERENCE / "site.json")


def test_every_recent_venture_in_todays_data_is_assessed_and_shown_once() -> None:
    histories = read_json(ROOT / "data" / "histories.json")
    recent = [v["id"] for v in histories["ventures"] if v["group"] == "seeded-2024-26"]
    assessed = [e["id"] for e in read_json(ROOT / "data" / "coverage.json")["entries"]]
    assert sorted(assessed) == sorted(recent), "data/coverage.json needs one entry for each recent venture"
    site = _build(ROOT / "data")
    assert sorted(s["id"] for s in site["seeds"] + site["past_seeds"]) == sorted(recent)
    assert site["startup_count"] == len(histories["ventures"])
    dates = [s["seed_date"] for s in site["seeds"]]
    assert dates == sorted(dates, reverse=True)
    recorded = {e["venture_id"] for e in site["record"]["entries"]}
    assert {s["id"] for s in site["seeds"] if s["range"]["shown"]} <= recorded


def test_place_formatting() -> None:
    assert (
        place(
            {
                "place": "Wellington, New Zealand, and Seattle, US",
                "city": "Wellington and Seattle",
                "country": "NZ",
            }
        )
        == "Wellington, New Zealand, and Seattle, US"
    )
    assert (
        place({"city": "Founded in NZ, moving to Austin", "country": "NZ"})
        == "Founded in NZ, moving to Austin"
    )
    assert place({"city": "Auckland, New Zealand", "country": "NZ"}) == "Auckland, New Zealand"
    assert place({"city": "Sydney, Australia", "country": "AU"}) == "Sydney, Australia"
    assert place({"city": "Christchurch", "country": "NZ"}) == "Christchurch, New Zealand"
    assert place({"city": "Melbourne", "country": "AU"}) == "Melbourne, Australia"
    by_id = {s["id"]: s for s in _build_reference()["seeds"]}
    assert by_id["nextwork"]["place"] == "Founded in NZ, moving to Austin"


def test_site_data_builds_with_exact_eight_recent_seeds_and_no_names_in_slider() -> None:
    site = _build_reference()
    ids = [s["id"] for s in site["seeds"]]
    assert len(ids) == 8
    assert ids[0] == "count"  # newest seed first
    assert {p["id"] for p in site["past_seeds"]} == {"captivate", "heartlab", "upstock"}
    assert site["scale_max"] == 50
    assert site["record"]["any_checked"] is False
    assert "nothing can be checked yet" in site["record"]["status_text"].lower()
    assert "may also be lower for new seeds" in site["caution"].lower()
    assert "fell between the two test years" in site["caution"].lower()
    slider_text = json.dumps(site["slider"]).lower()
    for venture in read_json(ROOT / "data" / "histories.json")["ventures"]:
        assert venture["name"].lower() not in slider_text, f"company name in slider: {venture['name']}"


def test_compare_ages_and_peers() -> None:
    site = _build_reference()
    by_id = {s["id"]: s for s in site["seeds"]}
    assert by_id["count"]["compare_ages"]["6"]["reached"] is False
    assert by_id["count"]["compare_ages"]["6"]["range"]["reason_code"] == "not_reached"
    assert by_id["contented"]["compare_ages"]["6"]["reached"] is True
    assert by_id["contented"]["compare_ages"]["6"]["range"]["shown"] is True
    assert by_id["contented"]["compare_ages"]["12"]["reached"] is False
    assert by_id["contented"]["compare_ages"]["12"]["range"]["reason_code"] == "not_reached"

    peers = {p["id"]: p for p in site["compare_peers"]}
    assert "heidi" in peers
    assert peers["heidi"]["compare_ages"]["6"]["range"]["reason_code"] == "resolved"
    assert peers["heidi"]["compare_ages"]["12"]["reached"] is True
    assert peers["heidi"]["compare_ages"]["12"]["range"]["reason_code"] == "resolved"
    assert peers["heidi"]["compare_ages"]["24"]["reached"] is True
    assert peers["heidi"]["compare_ages"]["24"]["range"]["reason_code"] == "resolved"
    assert peers["aether"]["compare_ages"]["12"]["reached"] is False
    assert peers["aether"]["compare_ages"]["12"]["look_alike_count"] is None
    assert peers["aether"]["compare_ages"]["24"]["reached"] is False
    assert format_range_words(10, 10, 200, "average")[0] == "about 10 in 100"


def test_ranges_overlap_and_scale_switches_to_100() -> None:
    a = {"shown": True, "low_pct": 10, "high_pct": 20}
    b = {"shown": True, "low_pct": 15, "high_pct": 30}
    c = {"shown": True, "low_pct": 25, "high_pct": 35}
    assert ranges_overlap(a, b) is True
    assert ranges_overlap(a, c) is False
    assert ranges_overlap({"shown": False}, a) is False

    d = ROOT / "data"
    ranges = read_json(d / "ranges.json")
    for row in ranges["grid"].values():
        for cell in row:
            cell["high_pct"] = 60
    site = build_site_data(
        read_json(d / "histories.json"),
        ranges,
        read_json(d / "trial.json"),
        read_json(d / "coverage.json"),
        read_json(d / "record.json"),
    )
    assert site["scale_max"] == 100


def test_build_main_handles_valid_and_broken_data_without_heavy_imports(tmp_path: Path) -> None:
    # Copy real data and schema into tmp_path
    shutil.copytree(ROOT / "data", tmp_path / "data")
    shutil.copytree(ROOT / "schema", tmp_path / "schema")
    assert build.main(tmp_path) == 0
    out_file = tmp_path / build.OUTPUT
    assert out_file.exists()
    data = read_json(out_file)
    assert data == _build(ROOT / "data")

    # Corrupt a file and ensure build returns 1
    write_json(tmp_path / "data" / "coverage.json", {"entries": "invalid"})
    assert build.main(tmp_path) == 1

    # Verify clean subprocess imports no heavy research libraries
    code = (
        "import sys, trajectories.build; "
        "assert trajectories.build.main() == 0; "
        "heavy = {'numpy', 'pandas', 'scipy', 'sklearn'} & {m.split('.')[0] for m in sys.modules}; "
        "assert not heavy, f'heavy imports loaded: {heavy}'"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
