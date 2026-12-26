# Explaining the project aloud

A quick guide for presenting Venture Trajectories clearly, with real numbers you can cite on the spot.

## Thirty-second version

Venture Trajectories compares eight young New Zealand startups against past funding rounds in two separate ways. One side tests six methods strictly forward in time on thousands of outside seeds, holds back ranges when evidence is thin, and falls back to the plain average because no method passed the range honesty mark. The other side matches real Venture Histories startups that had raised between half and double by the same seed age, and shows where they stood two years later and what happened afterwards. The two sides never mix.

## Worked examples from the real numbers

### 1. Why Contented's equal-weight shrinkage gives 6.6%

In the AI funding file, `12 of 201` seeds near Contented's size raised a labelled Series A (`6.0%`). With overall average `p0 = 0.10` and pull strength `k = 40`:

- Numerator: `12 + 40 * 0.10 = 16`
- Denominator: `201 + 40 = 241`
- Pulled rate: `16 / 241 = 6.6%` (90% range: `4.2%` to `9.5%`)

Notice how `k = 40` nudges a small noisy rate slightly toward `10%` without drowning out the 201 observations.

### 2. Contented on the live site

Contented raised a `US$2.48m` Seed on 11 February 2026 (`10.4` months old as of 25 December 2026).

- **Group range:** because no method passed the test, `average` is the fallback. The site looks up the integer age-`10` grid cell (`463` seeds labelled-only at `9.9%`; `451` seeds unlabelled-inclusive at `13.7%`, with `451` shown as the conservative smaller count) and prints `5 to 20 in 100` (outer ends of the two 90% Jeffreys intervals, `[7.83%, 16.58%]`, rounded outward: low end down to 5, high end up to 20, replacing the earlier nearest-5 rule).
- **Look-alikes:** 6 Venture Histories startups raised between half and double `US$2.48m` by 10 months: 2 raised a Series A within two years (Morse Micro, Tracksuit), 3 were still going without one at two years (Dawn Aerospace, Heidi, Winely), and 1 entered liquidation (Supie). Note how 24-month status differs from later outcomes: Heidi had no Series A at 24 months, then raised one at 26 months and a Series C by 2026.

### 3. Why `size_band` worked on Crunchbase but failed on AI

On Crunchbase 2010 to 2011 (`2,480` seeds, `326` raises), `size_band` beat `average` by `+6.38%` (`+5.00%` to `+7.63%`). On AI 2023 to 2024 (`232` seeds, `32` raises), `size_band` lost `-1.10%` (`-6.87%` to `+3.68%`). One possible reason is that raw US dollar bands can drift when typical seed sizes inflate between cohorts, though the AI test slice has too few raises to prove that. Methods that use rolling size rank (`weighted`, `monthly`, `trajectory`) stayed positive on both files (`+4.92%`, `+14.79%`, `+14.45%` on AI).

### 4. Why `average` is the fallback

No method passed the pre-committed `85%` range honesty pass mark on Crunchbase 2010 to 2011 (`1/10` to `4/10` groups inside their widened 90% range; plain average missed too, at `3/10`). Likely causes are Series A raising rates falling after 2007, Crunchbase's early years possibly holding more successful companies added later, and (for `average`) ignoring seed size while the check groups by size. Rather than weaken the pass mark after seeing the score, the site uses `average` as a fallback and keeps a public, dated log in `data/record.json`. The real clean test is scoring the methods on a newer funding file using seeds from after June 2026 once they are two years old.

## Likely questions and direct answers

- **"Why show a range if it doesn't predict this startup?"** While the plain average is used, it describes what happened to all AI seeds still without a Series A at that age in public news. It is a base-rate reference, never advice or a forecast for one named company.
- **"Isn't `56%` missing Series A rounds a problem?"** Yes, that is why the caution sits beside every shown range: only `37 of 85` AI firms founded since 2021 with Series B or later show an earlier Series A (`44%`), so the true rate may be higher than public news shows. The caution also notes it may be lower for new seeds, because the rate fell between the two test years in both files.
- **"Why is Drumbeat included while NextWork is held back?"** The rule marks a startup as AI when a source describes its product as built on AI. BusinessDesk calls Drumbeat an AI communications platform, so Drumbeat is included (with a note that three other reports do not mention AI, so this rests on one source). NextWork's sources say it teaches AI skills rather than describing a product built on AI, so it stays held back.
- **"How do we know old saved ranges won't be rewritten later?"** Each entry in `data/record.json` stores a SHA-256 hash linking the previous entry's hash and all immutable forecast fields. Those hashes catch an accidental edit, though someone could recalculate the whole chain. The public Git history is the stronger evidence.
