# Decisions

Choices made while building, with a brief reason for each.

1. **Raw files stay local.** Crunchbase 2013 and the AI funding CSV live under ignored `local/raw/`; only aggregated counts, schemas, and hashes are tracked.
2. **GitHub noreply author identity.** Keeps personal emails and real names out of git history and tracked files.
3. **Two sides never import each other.** `tests/test_boundaries.py` fails if funding-dataset modules (`seeds`, `methods`, `score`, `trial`, `ranges`) import Venture Histories modules (`histories`, `match`) or vice versa.
4. **Light build isolation.** `trajectories.build` and all site-data modules avoid `numpy`, `pandas`, `scipy`, and `sklearn`, so building `site.json` needs only `jsonschema`.
5. **Fixed Venture Histories commit.** `data/histories.json` pins commit `52e7363` (51 ventures, 391 sources, facts as of 25 December 2026) so results do not drift silently.
6. **Pre-committed pass marks stay untouched.** `average` won by default when every method missed the 85% range honesty mark on Crunchbase 2010 to 2011; marks were not loosened to rescue a model.
7. **Same-day Seed and Series A rule in AI file.** Six companies with same-day Seed and Series A announcements get `series_a_months = 0.0` (matching the earlier `12 of 201` and `22 of 196` checks), using stable `mergesort` tie order. Crunchbase keeps strict `funded_at > t0`.
8. **Exact grouped binomial likelihood in `monthly.py`.** Expanding person-month rows took minutes per run; grouping `(n, 4)` stretch counts is mathematically identical, leaves stretch intercepts unpenalised, and cuts runtime to ~2 minutes for the full trial.
9. **Completed-only inner splits and decoupled penalties.** Inner validation splits in `monthly.py` and `trajectory.py` keep only seeds with `follow_up_months >= 24.0`, and `trajectory.py` tunes `lam_diff` before `lam_beta` so `size_rank` penalty is not tuned on an intercept-only fit.
10. **Walk-forward bootstrap count.** `monthly`, `flow`, and `trajectory` use `bootstrap_draws = 25` inside the walk-forward loop so the full two-file, two-outcome, three-age trial stays fast; headline Brier comparisons use 1,000 paired bootstrap draws.
11. **Missing Series A count (`37 of 85`, 44%).** `count_missing_series_a` checks whether a Series B+ AI firm founded since 2021 has any Series A row. One AI company lists both Series A and Series B on the same day; strictly earlier Series A would be `36 of 85` (42%).
12. **Strict AI coverage calls.** `data/coverage.json` marks a recent venture `is_ai: true` only when a linked source describes its product as built on AI. Borderline calls (`Drumbeat` and `NextWork`) are set to `false` until clearer sources say otherwise.
13. **`COUNT` gets a range but no look-alikes.** Its Seed round amount (`US$6.50m`) is known and AI-backed, while `early_rounds_missing` is true in Venture Histories, so it gets a group range and zero look-alikes.
14. **Hash-chained append-only record.** `data/record.json` links each saved range with SHA-256 over `prev_hash` and immutable forecast fields. Later `outcome` and `checked_on` updates leave the chain intact; editing any forecast field fails `trajectories.check`.
15. **Earlier Venture Histories peers on Compare.** None of the eight recent NZ seeds has reached 12 months yet, so `site.json` includes 28 earlier Venture Histories seeds in `compare_peers` so Compare's 12- and 24-month views work. Unassessed older peers show `"resolved"` rather than `"not_ai"`.
16. **Stopped ventures and 48-month chart clipping.** Compare marks stopped peers as not reached past their stop age (`look_alike_count: null`), and `TrajectoryChart` clips plotted curves flat at 48 months so long-lived outliers do not compress recent seeds or spike vertically.
17. **Package line budget.** After removing duplicated helpers (`bootstrap_range`, `completed_split`, `make_fitters`, `_missing_sources`), `trajectories/` sits at 2,281 non-blank lines (2,653 raw lines under `ruff format`, every file at most 289 lines). `test_repository_budgets` enforces both non-blank (`<= 2,500`) and raw (`<= 2,700`) limits.
18. **Design continuity with Venture Histories.** The site reuses Venture Histories' colour tokens, bundled Inter typeface, hash routing, light and dark modes, 44 px tap targets, and phone stack tables so both sites read as one family.
19. **Private-repo guard on Pages publish.** `.github/workflows/publish.yml` checks that `github.event.repository.private` is false so merges to `main` stay green while the repository is private and deploy automatically once public.
20. **Closed-peer wording in look-alikes.** `match.py` reports closing status and stop date as "what came later" for peers closed within 24 months rather than citing an earlier funding round before closure.
