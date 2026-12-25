import { useState } from "react";
import { site } from "../data";
import { RangeBar } from "../parts/RangeBar";
import { links } from "../route";

/** Two sliders doing pure lookup in precomputed grid cells. Zero company names on this page. */
export function Range() {
  const sizes = site.slider.sizes_usd_m;
  const ages = site.slider.ages_months;
  const defaultSizeIdx = Math.max(0, sizes.indexOf(2.5));
  const defaultAgeIdx = Math.max(0, ages.indexOf(6));

  const [sizeIdx, setSizeIdx] = useState(defaultSizeIdx);
  const [ageIdx, setAgeIdx] = useState(defaultAgeIdx);

  const sizeM = sizes[sizeIdx] ?? sizes[0] ?? 2.5;
  const ageM = ages[ageIdx] ?? ages[0] ?? 6;
  const sizeKey = sizeM.toFixed(1);
  const cell = site.slider.cells[sizeKey]?.[ageIdx] ?? {
    shown: false,
    reason_code: "too_few",
    reason: "There aren't enough similar seeds.",
  };

  return (
    <>
      <h1 tabIndex={-1}>Explore the AI range</h1>
      <p className="lead">
        See how Series A rates from outside AI rounds change with seed age. Seed size stays flat under{" "}
        {site.method_label}.
      </p>

      <div className="sliders">
        <div>
          <label htmlFor="slider-size">Seed size: US${sizeM.toFixed(1)}m</label>
          <input
            id="slider-size"
            type="range"
            min={0}
            max={Math.max(0, sizes.length - 1)}
            step={1}
            value={sizeIdx}
            onChange={(e) => setSizeIdx(Number(e.target.value))}
          />
          <div className="rticks" aria-hidden="true">
            <span>US${sizes[0]?.toFixed(1)}m</span>
            <span>US${sizes.at(-1)?.toFixed(1)}m</span>
          </div>
        </div>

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
              From {site.dataset_years} outside AI funding rounds ({site.method_label}).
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
