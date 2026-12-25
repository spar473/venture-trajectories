# Explaining the project aloud

A quick guide for presenting Venture Trajectories clearly, with real numbers you can cite on the spot.

## Thirty-second version

Venture Trajectories compares eight young New Zealand startups against past funding rounds in two separate ways. One side tests six forecasting models strictly forward in time on thousands of outside seeds to build rough AI group ranges, while refusing to hide behind thin evidence. The other side matches real Venture Histories startups that had raised between half and double by the same seed age, and shows where they stood two years later and what happened afterwards. The two sides never mix.

## Worked examples from the real numbers

### 1. Why Contented's equal-weight shrinkage gives 6.6%

In the AI funding file, `12 of 201` seeds near Contented's size raised a labelled Series A (`6.0%`). With overall average `p0 = 0.10` and pull strength `k = 40`:

- Numerator: `12 + 40 * 0.10 = 16`
- Denominator: `201 + 40 = 241`
- Pulled rate: `16 / 241 = 6.6%` (90% range: `4.2%` to `9.5%`)

Notice how `k = 40` nudges a small noisy rate slightly toward `10%` without drowning out the 201 observations.

### 2. Contented on the live site

Contented raised a `US$2.48m` Seed on 11 February 2026 (`10.4` months old as of 25 December 2026).

- **Group range:** because `average` won the method test, the site looks up the integer age-`10` grid cell (`463` seeds labelled-only at `9.9%`; `451` seeds unlabelled-inclusive at `13.7%`, with `451` shown as the conservative smaller count) and prints `10 to 15 in 100` (outer ends of the two 90% Jeffreys intervals, `[7.83%, 16.58%]`, rounded to the nearest 5). At Contented's exact `10.4` months, the rounded outer interval is `5 to 15 in 100`.
- **Look-alikes:** 6 Venture Histories startups raised between half and double `US$2.48m` by 10 months: 2 raised a Series A within two years (Morse Micro, Tracksuit), 3 were still going without one at two years (Dawn Aerospace, Heidi, Winely), and 1 entered liquidation (Supie). Note how 24-month status differs from later outcomes: Heidi had no Series A at 24 months, then raised one at 26 months and a Series C by 2026.

### 3. Why `size_band` worked on Crunchbase but failed on AI

On Crunchbase 2010 to 2011 (`2,480` seeds, `326` raises), `size_band` beat `average` by `+6.38%` (`+5.00%` to `+7.63%`). On AI 2023 to 2024 (`232` seeds, `32` raises), `size_band` lost `-1.10%` (`-6.87%` to `+3.68%`). Raw US dollar bands break when typical seed sizes inflate between cohorts. Methods that use rolling size rank (`weighted`, `monthly`, `trajectory`) stayed positive on both files (`+4.92%`, `+14.79%`, `+14.45%` on AI).

### 4. Why `average` still won

Every method missed the pre-committed `85%` range honesty pass mark on Crunchbase 2010 to 2011 (`1/10` to `4/10` groups inside their widened 90% range). Raising rates fell steeply from 2005 to 2007 into 2010 to 2011, so intervals calibrated on earlier years sat too high. Rather than weaken the pass mark after seeing the score, the site uses `average` and saves dated ranges in `data/record.json` for a clean check after two years.

## Likely questions and direct answers

- **"Why show a range if it doesn't predict this startup?"** It describes what happened to a large group of similar seeds in public news. It is a base-rate reference, never advice or a forecast for one named company.
- **"Isn't `44%` missing Series A rounds a problem?"** Yes, that is why the caution sits beside every shown range: only `37 of 85` AI firms founded since 2021 with Series B or later show an earlier Series A, so the true rate is likely higher than public news shows.
- **"Why are Drumbeat and NextWork held back?"** The rule says mark a startup as AI only when a source describes its product as built on AI. Those two are borderline, so we chose the stricter `false` default rather than overstate coverage.
- **"How do we know old saved ranges won't be rewritten later?"** Each entry in `data/record.json` stores a SHA-256 hash linking the previous entry's hash and all immutable forecast fields. `python run_checks.py` fails immediately if any saved number or word changes.
