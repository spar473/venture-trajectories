import { useState } from "react";
import { comparableById, rangesOverlap, site } from "../data";
import { Name } from "../parts/Mark";
import { RangeBar } from "../parts/RangeBar";
import { type ChartSeries, TrajectoryChart } from "../parts/TrajectoryChart";
import { links, replaceRoute } from "../route";
import type { ComparableVenture } from "../types";

type AgeKey = "today" | "6" | "12" | "24";

const AGE_BUTTONS: { key: AgeKey; label: string }[] = [
  { key: "today", label: "Today" },
  { key: "6", label: "6 months" },
  { key: "12", label: "12 months" },
  { key: "24", label: "24 months" },
];

export function chosenComparables(ids: string[]): ComparableVenture[] {
  const picked: ComparableVenture[] = [];
  for (const id of ids) {
    const found = comparableById(id);
    if (found && !picked.some((p) => p.id === found.id)) picked.push(found);
  }
  if (picked.length >= 2) return picked.slice(0, 3);
  for (const fallback of ["contented", "marloo", "sterling"]) {
    const found = comparableById(fallback);
    if (found && !picked.some((p) => p.id === found.id)) picked.push(found);
    if (picked.length >= 2) break;
  }
  return picked.slice(0, 3);
}

function anyRangeOverlaps(items: ComparableVenture[], age: AgeKey): boolean {
  for (let i = 0; i < items.length; i++) {
    for (let j = i + 1; j < items.length; j++) {
      if (rangesOverlap(items[i]!.compare_ages[age].range, items[j]!.compare_ages[age].range)) {
        return true;
      }
    }
  }
  return false;
}

export function Compare({ ids }: { ids: string[] }) {
  const [age, setAge] = useState<AgeKey>("today");
  const picked = chosenComparables(ids);
  const slotIds = [picked[0]?.id ?? "", picked[1]?.id ?? "", picked[2]?.id ?? ""];

  const updateSlot = (slot: number, value: string) => {
    const next = [...slotIds];
    next[slot] = value;
    const cleaned = next.filter(Boolean);
    replaceRoute(links.compare(cleaned));
  };

  const series: ChartSeries[] = picked.map((v, slot) => ({
    id: v.id,
    name: v.name,
    curve: v.curve,
    slot,
  }));
  const overlap = anyRangeOverlaps(picked, age);
  const guideMonth = age === "today" ? null : Number(age);

  return (
    <>
      <h1 tabIndex={-1}>Compare startups</h1>
      <p className="lead">
        Compare two or three ventures today, or line them up at 6, 12, or 24 months after Seed.
      </p>

      <div className="pick">
        {[0, 1, 2].map((slot) => (
          <div key={slot}>
            <label htmlFor={`pick-${slot}`}>
              {slot === 2 ? "Third venture (optional)" : `Venture ${slot + 1}`}
            </label>
            <select
              id={`pick-${slot}`}
              value={slotIds[slot]}
              style={{ borderBottomColor: `var(--c${slot})` }}
              onChange={(e) => updateSlot(slot, e.target.value)}
            >
              {slot === 2 && <option value="">None</option>}
              <optgroup label="Recent NZ seeds">
                {site.seeds.map((s) => (
                  <option
                    key={s.id}
                    value={s.id}
                    disabled={slotIds.some((other, idx) => idx !== slot && other === s.id)}
                  >
                    {s.name}
                  </option>
                ))}
              </optgroup>
              <optgroup label="Earlier Venture Histories seeds">
                {site.compare_peers.map((p) => (
                  <option
                    key={p.id}
                    value={p.id}
                    disabled={slotIds.some((other, idx) => idx !== slot && other === p.id)}
                  >
                    {p.name}
                  </option>
                ))}
              </optgroup>
            </select>
          </div>
        ))}
      </div>

      <div className="age-bar" role="group" aria-label="Compare at age">
        {AGE_BUTTONS.map((btn) => (
          <button
            key={btn.key}
            type="button"
            aria-pressed={age === btn.key}
            onClick={() => setAge(btn.key)}
          >
            {btn.label}
          </button>
        ))}
      </div>

      <TrajectoryChart
        series={series}
        guideMonth={guideMonth}
        legend="compare"
        caption={`Cumulative money raised by ${picked.map((v) => v.name).join(", ")} since Seed.`}
      />

      {overlap && (
        <p className="notice" role="status">
          Shown ranges overlap and are too close to tell apart.
        </p>
      )}

      <table className="side stack">
        <caption className="vh">Side by side comparison</caption>
        <thead>
          <tr>
            <td />
            {picked.map((v, slot) => (
              <th key={v.id} scope="col" style={{ borderBottomColor: `var(--c${slot})` }}>
                <Name slot={slot}>{v.name}</Name>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Total raised (incl. pre-seed)</th>
            {picked.map((v) => (
              <td key={v.id} data-l={v.name} className="amount">
                {v.compare_ages[age].raised_text}
              </td>
            ))}
          </tr>
          <tr>
            <th scope="row">Time between rounds</th>
            {picked.map((v) => (
              <td key={v.id} data-l={v.name}>
                {v.compare_ages[age].gap_text}
              </td>
            ))}
          </tr>
          <tr>
            <th scope="row">Look-alikes</th>
            {picked.map((v) => {
              const count = v.compare_ages[age].look_alike_count;
              const resolved = v.compare_ages[age].range.shown === false && v.compare_ages[age].range.reason_code === "resolved";
              return (
                <td key={v.id} data-l={v.name}>
                  {resolved ? "Past two years" : count === null ? "Not available" : count}
                </td>
              );
            })}
          </tr>
          <tr>
            <th scope="row">
              AI Series A range (0 to {site.scale_max} in 100)
              <span className="sub">Seeds still without one at that age</span>
            </th>
            {picked.map((v, slot) => {
              const rng = v.compare_ages[age].range;
              return (
                <td key={v.id} data-l={v.name}>
                  {!rng.shown && rng.reason_code === "resolved" ? (
                    <a className="rnone" href={v.venture_histories_url}>
                      {rng.reason}
                    </a>
                  ) : (
                    <RangeBar range={rng} colour={`var(--c${slot})`} />
                  )}
                </td>
              );
            })}
          </tr>
        </tbody>
      </table>
    </>
  );
}
