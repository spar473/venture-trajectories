# Method

This study answers two separate questions about a young startup that has raised a Seed round:

1. Out of a large outside group of AI seeds at the same age, roughly how many raised a Series A within two years?
2. Which real startups in Venture Histories had raised a similar amount by the same seed age, and what happened to them?

The two sides never mix. Group percentages come only from outside funding files (counts only, never Venture Histories names). Named comparisons come only from Venture Histories and never become a percentage.

## Six tested methods

Every method exposes `fit(history)` and `predict(seed, age)`, returning a rate, a 90% range, and the group size. Size rank is a seed's mid-rank (0 to 1) among seeds announced in the 365 days strictly before it, never the calendar year.

1. **`average`**: overall Series A rate of completed past seeds still at risk at `age`, with a Jeffreys 90% interval from $\mathrm{Beta}(s + 0.5,\; n - s + 0.5)$.
2. **`size_band`**: same calculation restricted to seeds between half and double the target's US dollar amount, falling back to `average` when fewer than five match.
3. **`weighted`**: Gaussian kernel weights on rolling size rank $r$, shrunk toward the overall average $p_0$ using Kish effective size $n = (\sum w_i)^2 / \sum w_i^2$, with $(h, k)$ tuned strictly inside history:
   $$
   w_i = \exp\left(-\frac{1}{2}\left(\frac{r_i - r}{h}\right)^2\right), \quad p = \frac{n\hat{p} + kp_0}{n + k}
   $$
4. **`monthly`**: discrete-time logistic hazard across four six-month stretches, fitted by exact grouped binomial likelihood with L2 shrinkage on the size-rank slope (stretch intercepts effectively unpenalised, with a tiny `1e-4` ridge for numerical stability).
5. **`flow`**: competing-risks differential equations with piecewise-constant raising rate $a$ and closure rate $c$ over each six-month stretch:
   $$
   S' = -(a + c)S, \quad A' = aS, \quad C' = cS, \quad A(t) = \frac{a}{a + c}\bigl(1 - e^{-(a+c)t}\bigr)
   $$
   Verified against a fourth-order Runge-Kutta solver. The AI file records no closures, so $c = 0$ and silence means "not seen to raise".
6. **`trajectory`**: covariate flow model with $a_{i,j} = \exp(\alpha_j + x_i^\top \beta)$, smoothness penalty $\lambda_d$ on adjacent stretch intercepts, and L2 penalty $\lambda_\beta$ on $\beta$. Features are added one at a time (`size_rank`, trailing Series A `market` ratio, `country`, and `industry` on Crunchbase only) and kept only when validation Brier score inside history improves.

Methods 4 to 6 build 90% intervals by company-level bootstrap resampling and refitting.

## Walk-forward test and pass marks

Forecasts are scored strictly forward in time: on day $D$, every method sees the identical history of seeds announced before $D$, and a past seed teaches the 24-month rate only once its 24 months finished before $D$. Settings are tuned inside history on completed seeds only.

Both funding files are scored twice: labelled Series A rounds only (headline), and labelled plus unlabelled later rounds. Slices with fewer than 50 raises are marked "too few to judge".

| Question | Pre-committed pass mark |
|---|---|
| Beats plain average | Brier score at least 2% lower, whole 90% paired bootstrap range above 0 |
| Earns its complexity | Beats the simplest passing method with whole 90% range above 0 |
| Honest ranges | At least 85% of year-by-size groups (5 per year) land inside their widened 90% range |
| Holds across files | Same direction in both files (rely on Crunchbase when AI raises < 50) |

## Results (labelled Series A, age 0)

**Crunchbase 2010 to 2011** ($n = 2{,}480$ seeds, 326 raises, 1,084 non-US seeds with 85 raises):

| Method | Brier | Gain vs average (90% range) | Non-US gain | Ranges hit |
|---|---:|---:|---:|---:|
| `average` | 0.11852 | 0.00% | 0.00% | 3/10 (30%) |
| `size_band` | 0.11096 | +6.38% (+5.00% to +7.63%) | +10.24% | 4/10 (40%) |
| `weighted` | 0.11454 | +3.36% (+2.24% to +4.44%) | +3.83% | 1/10 (10%) |
| `monthly` | 0.11185 | +5.63% (+4.35% to +6.79%) | +8.84% | 2/10 (20%) |
| `flow` | 0.11648 | +1.72% (+1.23% to +2.26%) | +5.03% | 4/10 (40%) |
| `trajectory` | 0.11243 | +5.14% (+3.45% to +6.71%) | +15.91% | 2/10 (20%) |

Stepwise `trajectory` search (full-dataset diagnostic fit, separate from the walk-forward scores above) on Crunchbase kept `size_rank` (`0.108484` to `0.103507`) and `industry` (`0.103507` to `0.103319`), and rejected `market` (`0.104095`) and `country` (`0.104026`).

**AI 2023 to 2024** ($n = 232$ seeds, 32 raises, 5 non-US raises, so flagged too few to judge):

| Method | Brier | Gain vs average (90% range) | Ranges hit |
|---|---:|---:|---:|
| `average` | 0.12604 | 0.00% | 6/10 (60%) |
| `size_band` | 0.12742 | -1.10% (-6.87% to +3.68%) | 8/10 (80%) |
| `weighted` | 0.11984 | +4.92% (+2.22% to +7.65%) | 8/10 (80%) |
| `monthly` | 0.10739 | +14.79% (+8.48% to +21.04%) | 9/10 (90%) |
| `flow` | 0.11811 | +6.29% (+1.15% to +12.28%) | 5/10 (50%) |
| `trajectory` | 0.10782 | +14.45% (+8.15% to +20.93%) | 9/10 (90%) |

Stepwise `trajectory` search (full-dataset diagnostic fit) on AI kept `size_rank` (`0.108908` to `0.098090`) and `country` (`0.098090` to `0.096138`), and rejected `market` (`0.098805`).

**Why `average` is the fallback:** No method passed the 85% range honesty mark on Crunchbase 2010 to 2011 (`1/10` to `4/10`; plain average also hit only `3/10`). Likely causes include Series A raising rates falling between 2005 to 2007 and 2010 to 2011, Crunchbase's early years possibly holding more successful companies because they were added later, and (for `average`) ignoring seed size while the check groups by size. Completed-cohort methods (`average`, `size_band`, `weighted`) train only on seeds with 24 months finished before the cutoff, whereas survival models (`monthly`, `flow`, `trajectory`) also use right-censored exposure up to the cutoff. Pass marks were committed before scoring and left untouched, so `average` is the fallback used to build `data/ranges.json`. Under `average`, age shifts the range (`10 to 25 in 100` at 0m, `up to 10 in 100` at 18m) while seed size stays flat.

**Seed size carries information:** Even though no method passed the range check, the weighted rate (`weighted`) is the fair comparison for seed size: it uses the same finished seeds as `average` and adds only size rank. It beats `average` in all 12 combinations of file, outcome, and age, with the whole 90% range above zero. Because the 12 combinations overlap and the AI file has too few raises, this is a strong hint, not proof. The month-by-month model (`monthly`) and our own model (`trajectory`) gain more in almost every combination (and in the headline tests above), but both also learn from seeds younger than 24 months, which `average` cannot, so part of their gain may come from fresher data rather than seed size.

## Ranges, hold-back rules and look-alikes

Shown ranges take the outer ends of the two 90% intervals (labelled only, and with unlabelled later rounds), rounded outward to multiples of 5 on integer ages `0..18` (low end down, high end up, replacing the earlier nearest-5 rule so no shown range is narrower than the calculated interval). Zero is never printed (e.g. `up to 10 in 100`). Ranges are held back when a venture is resolved or past two years, its seed amount is unknown, it is not an AI product (`data/coverage.json`), or fewer than 100 similar seeds exist.

A Venture Histories startup is a look-alike when it has no `early_rounds_missing` flag, raised between half and double the subject's total by the same seed age, had not raised a Series A or stopped by that age, and was followed for at least 24 months (or stopped earlier). Matches sort closest first and group by 24-month outcome (`raised a Series A`, `still going`, `closed or sold`), with later events stated separately. Fewer than five matches triggers a too-few-to-show-a-pattern note.

## Limits

- Both historical files were inspected before this test, so this is not a blind hold-out. `data/record.json` is a public, dated log (with about five ventures and rates near 15 in 100, seeing none raise is quite likely even if the ranges are right, so it cannot prove honesty). The real clean test is scoring the methods on a newer funding file, using seeds from after June 2026 once they are two years old.
- Unreported Series A rounds bias raw counts downward (only 37 of 85 AI companies founded since 2021 with Series B or later show an earlier Series A, or 44%), so the real rate may be higher.
- The real rate may also be lower for new seeds: in both files, the labelled Series A rate fell between the two test years (`data/trial.json`, age 0):

| File | Earlier year | Later year |
|---|---|---|
| Crunchbase | 2010: 161 of 933 (17%) | 2011: 165 of 1,547 (11%) |
| AI | 2023: 26 of 153 (17%) | 2024: 6 of 79 (8%, very few raises) |
- Funding files omit product quality, revenue, burn rate, customers, team strength, and private deals.
