# Data

Every file shown on the site comes from three public sources, checked and combined into plain JSON files under `data/`.

## Sources and licences

| Source | Role | Tracked here? | Licence |
|---|---|---|---|
| [Venture Histories](https://github.com/spar473/venture-histories) at the commit named in `data/histories.json` | Startups, their funding rounds and their sources | Yes (`data/histories.json`) | CC BY 4.0 |
| AI Startup Funding Rounds 2021 to 2026 (Fliar BI, 2026, DOI `10.17632/p53tv2j78f.1`) | Seed and follow-on rounds used for `ranges.json` and the AI trial slice | Local only (`local/raw/ai_startup_funding_sample.csv`); derived counts tracked | CC BY-NC 4.0 |
| Crunchbase 2013 snapshot (`objects.csv`, `funding_rounds.csv`) | Historical 2005 to 2013 method test (2,480 test seeds in 2010 to 2011) | Local only (`local/raw/crunchbase2013/`); derived scores tracked | CC BY |

Code in this repository is under the [MIT License](../LICENSE). Wording and Venture Histories facts are under CC BY 4.0, and derived files (`data/ranges.json`, `data/trial.json`, `data/record.json`) are under CC BY-NC 4.0. See [LICENSE-DATA](../LICENSE-DATA).

## Tracked data files

| File | Contents |
|---|---|
| `data/histories.json` | Normalised Venture Histories snapshot and source metadata at one git commit |
| `data/trial.json` | Walk-forward test scores for all six methods, pass marks, baselines, and fallback choice (`average`) |
| `data/ranges.json` | Precomputed 30 x 19 grid of outward-rounded 90% ranges by seed size and age, plus raw bounds and group sizes |
| `data/coverage.json` | AI product check (`is_ai`, reason, source URL) for every `seeded-2024-26` ventures |
| `data/record.json` | Public, dated append-only log of shown ranges with `recorded_on`, `facts_as_of`, and SHA-256 hash links |

Schemas for every tracked data file live in `schema/*.schema.json` and are validated on every run of `python run_checks.py`.

## Known gaps

- **Unreported Series A rounds.** In the AI file, only 37 of 85 AI companies founded since 2021 with a Series B or later show an earlier Series A (44%). One AI company lists both Series A and Series B on the same day; strictly earlier Series A would be 36 of 85 (42%).
- **No closures in the AI file.** A startup that stops announcing rounds is treated as "not seen to raise", never "closed".
- **Small AI test window.** Only 32 labelled Series A raises fall in 2023 to 2024 (and 5 non-US raises), so the AI test alone is too small to judge methods.
- **Missing early money.** Venture Histories flags `COUNT` with `early_rounds_missing: true`, so it receives no look-alikes and does not count as one.
- **Date limits.** Both outside funding files were examined before running the trial. `data/record.json` is a public, dated log (too few ventures to prove honesty). The real clean test requires scoring the methods on a newer funding file using seeds from after June 2026 once they are two years old.

## Rebuilding

Without raw files, anyone can validate data files and rebuild the site JSON:

```powershell
pip install -e .
python -m trajectories.check
python -m trajectories.build
```

With local raw copies placed at `local/raw/crunchbase2013/{objects.csv,funding_rounds.csv}` and `local/raw/ai_startup_funding_sample.csv`:

```powershell
pip install -e ".[dev,research]"
python -m trajectories.histories --commit <40-char-sha> --source-dir <path-to-venture-histories>
python -m trajectories.trial --cb local/raw/crunchbase2013 --ai local/raw/ai_startup_funding_sample.csv
python -m trajectories.ranges --ai local/raw/ai_startup_funding_sample.csv
python -m trajectories.record
python -m trajectories.build
```

`data/trial.json` and `data/ranges.json` are deterministic and record the SHA-256 fingerprints of the raw files used to build them.
