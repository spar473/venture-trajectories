# Venture Trajectories

Compares eight young New Zealand startups against past funding rounds in two separate ways: rough AI group ranges from a large outside funding file, and named Venture Histories startups that had raised between half and double by the same seed age.

![The Seeds front page: eight recent New Zealand startups newest first with seed age, seed size, look-alike count, and fixed-scale AI group ranges](docs/screens/seeds.png)

Open any startup to see its funding curve alongside its look-alikes, compare two or three ventures at the same seed age, explore the range slider without company names, inspect the public dated log, or read how all six tested methods scored.

![One venture page showing Contented alongside six look-alike Venture Histories startups](docs/screens/venture-contented.png)

Compare two or three ventures side by side across Today, 6, 12, or 24 months on one shared scale. When shown ranges overlap, the page says they are too close to tell apart.

![Compare page showing Contented, Marloo, and Heidi on a shared 48-month trajectory chart](docs/screens/compare.png)

## What it can't tell you

- **What one company will do next.** Ranges describe a large past group and are never advice or a forecast for any named startup.
- **Every Series A round.** Some rounds never reach public news: only 37 of 85 AI companies founded since 2021 with a Series B or later show an earlier Series A (44%), so the true rate may be higher.
- **Whether look-alikes reflect typical odds.** Venture Histories' 51 startups were chosen, not sampled, and include many well-known successes. These are examples, not odds.
- **Whether past markets match today.** Every tested method missed the pre-committed 85% range honesty mark on Crunchbase 2010 to 2011 (plain average hit 3 of 10 too). Likely causes are falling raising rates after 2007, early Crunchbase years possibly holding more later-added successes, and (for plain average) ignoring seed size while the check groups by size.
- **Product, revenue, or team quality.** Funding files record only announced rounds, amounts, dates, and basic sector tags.
- **A blind hold-out score.** Both historical files were inspected before the test. `data/record.json` is a public, dated log (too few ventures to prove honesty). The real clean test is scoring the methods on a newer funding file using seeds from after June 2026 once they are two years old.

## Run it yourself

You need Python 3.12 or later and Node 26 (22.22.2 and 24.15 or later also work). Everything runs without the local raw CSV files.

```powershell
pip install -e ".[dev,research]"
npm ci --prefix site
npm run dev --prefix site
```

To only validate data and rebuild `site/src/generated/site.json`, `pip install -e .` and `python -m trajectories.build` are enough. To run every check (lint, format, schemas, Python and notebook tests, type check, site tests, and build):

```powershell
python run_checks.py
```

## How it works

Outside funding files (`seeds`, `methods`, `score`, `trial`, `ranges`) never import Venture Histories modules (`histories`, `match`), and vice versa. Light build modules avoid `numpy`, `pandas`, `scipy`, and `sklearn`.

| Path | What it is |
|---|---|
| `data/` | Checked JSON snapshots (`histories.json`, `trial.json`, `ranges.json`, `coverage.json`, `record.json`) |
| `schema/` | Draft 2020-12 JSON Schemas for every file in `data/` |
| `trajectories/` | Python modules for importing, testing, calculating, checking, and building `site.json` |
| `site/` | Six-page static site in React, TypeScript, and Vite |
| `notebooks/` | Six short teaching lessons that run without raw files |
| `tests/` | Unit, boundary, privacy, wording, budget, and notebook execution tests |
| `docs/` | [Method](docs/METHOD.md), [decisions](docs/DECISIONS.md), [data and rebuild steps](docs/DATA.md), and [how to explain it aloud](docs/LEARN.md) |

## Learning the method

The six notebooks in `notebooks/` teach the statistics behind the site from scratch using `data/trial.json` and invented seeds (no raw files needed): Jeffreys intervals, shrinkage toward the average, walk-forward scoring, competing-risks flow equations with a Runge-Kutta solver, stepwise covariate modelling, and range calibration.

## Licences

- **Code** is under the [MIT License](LICENSE).
- **Wording and Venture Histories facts** (`data/histories.json`, `docs/`, and site text) are under [CC BY 4.0](LICENSE-DATA).
- **Derived group files** are under CC BY-NC 4.0: `data/ranges.json` and `data/record.json` come from AI Startup Funding Rounds 2021 to 2026 (Fliar BI, 2026, DOI `10.17632/p53tv2j78f.1`), and `data/trial.json` uses both that file and Crunchbase 2013 (CC BY).

The bundled typeface, [Inter](https://github.com/rsms/inter), is under the SIL Open Font License.

## Report a mistake

[Open an issue](https://github.com/spar473/venture-trajectories/issues) with the startup's name, what is wrong, and a public link showing the correction.
