import { useState } from "react";
import { site } from "../data";
import { RangeBar } from "../parts/RangeBar";
import { links } from "../route";

/** One age slider doing pure lookup in precomputed grid cells. Zero company names on this page. */
export function Range() {
  const ages = site.slider.ages_months;
  const defaultAgeIdx = Math.max(0, ages.indexOf(6));
  const [ageIdx, setAgeIdx] = useState(defaultAgeIdx);

  const ageM = ages[ageIdx] ?? ages[0] ?? 6;
  const sizeKey = (site.slider.sizes_usd_m[0] ?? 2.5).toFixed(1);
  const cell = site.slider.cells[sizeKey]?.[ageIdx] ?? {
    shown: false,
    reason_code: "too_few",
    reason: "There aren't enough similar seeds.",
  };

  return (
    <>
      <h1 tabIndex={-1}>Explore the AI range</h1>
      <p className="lead">
        Move the age slider to see how AI Series A rates change with months since seed.
      </p>

      <div className="sliders">
        <div>
          <label htmlFor="slider-age">
            Months since seed: {ageM} {ageM === 1 ? "month" : "months"}
          </label>
          <input
            id="slider-age"
            type="range"
            min={0}
            max={Math.max(0, ages.length - 1)}
            step={1}
            value={ageIdx}
            onChange={(e) => setAgeIdx(Number(e.target.value))}
          />
          <div className="rticks" aria-hidden="true">
            <span>{ages[0]}m</span>
            <span>{ages.at(-1)}m</span>
          </div>
        </div>
      </div>

      <section className="panel" aria-live="polite" aria-labelledby="slider-result-heading">
        <h2 id="slider-result-heading">Group range</h2>
        <RangeBar range={cell} showTicks />
        {cell.shown && (
          <>
            <p style={{ marginTop: 12 }}>{cell.text}</p>
            <p className="s m">
              Only includes seeds still without a Series A at this age. From {site.dataset_years} outside
              AI funding rounds ({site.method_label}).
            </p>
          </>
        )}
        <p className="s m">
          {site.slider.note} <a href={links.method}>See the method test.</a>
        </p>
        <p className="caution">{site.caution}</p>
      </section>
    </>
  );
}
