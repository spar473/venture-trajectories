import { useLayoutEffect, useRef, useState } from "react";
import { fmtUsd } from "../data";
import { useNarrow } from "../useNarrow";
import { Mark, Name } from "./Mark";

export interface ChartSeries {
  id: string;
  name: string;
  curve: [number, number][];
  slot: number | null; // null = subject in ink, -1 = look-alike in grey, 0/1/2 = Compare colours
  stopped?: boolean;
  endMonths?: number;
}

interface Props {
  series: ChartSeries[];
  caption: string;
  guideMonth?: number | null;
  legend?: "venture" | "compare";
}

const RIGHT = 20;
const TOP = 16;
const BOTTOM = 48;
const MIN_USD = 0.25;

function clipCurve(pts: [number, number][], maxMonths: number): { plotted: [number, number][]; clipped: boolean } {
  const inside = pts.filter(([m]) => m <= maxMonths);
  const clipped = inside.length < pts.length;
  if (!clipped || inside.length === 0) return { plotted: inside, clipped };
  const last = inside.at(-1)!;
  if (last[0] < maxMonths) return { plotted: [...inside, [maxMonths, last[1]]], clipped };
  return { plotted: inside, clipped };
}

function stepPath(pts: [number, number][], x: (m: number) => number, y: (u: number) => number): string {
  if (pts.length === 0) return "";
  const segs: string[] = [];
  for (let i = 0; i < pts.length; i++) {
    const [m, u] = pts[i]!;
    if (i === 0) {
      segs.push(`M${x(m).toFixed(1)} ${y(u).toFixed(1)}`);
    } else {
      const prevU = pts[i - 1]![1];
      segs.push(`L${x(m).toFixed(1)} ${y(prevU).toFixed(1)}`);
      if (u !== prevU) segs.push(`L${x(m).toFixed(1)} ${y(u).toFixed(1)}`);
    }
  }
  return segs.join("");
}

/** Log-scale cumulative money raised vs months since Seed (capped at 48m), with a folded table. */
export function TrajectoryChart({ series, caption, guideMonth = null, legend = "venture" }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const [boxWidth, setBoxWidth] = useState<number | null>(null);
  const narrow = useNarrow();
  useLayoutEffect(() => {
    const el = box.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const measure = () => {
      if (el.clientWidth > 0) setBoxWidth(Math.max(280, Math.round(el.clientWidth)));
    };
    measure();
    const watch = new ResizeObserver(measure);
    watch.observe(el);
    return () => watch.disconnect();
  }, []);
  const width = boxWidth ?? (narrow ? 360 : 680);
  const height = narrow ? 250 : 320;
  const left = narrow ? 52 : 62;

  const rawMaxM = Math.max(24, ...series.flatMap((s) => s.curve.map(([m]) => m)), guideMonth ?? 0);
  const maxMonths = Math.min(48, Math.ceil(rawMaxM / 6) * 6);

  const prepared = series.map((s) => ({ ...s, ...clipCurve(s.curve, maxMonths) }));
  const plottedPts = prepared.flatMap((s) => s.plotted);
  const maxUsdRaw = Math.max(10, ...plottedPts.map(([, u]) => u));
  const maxUsd = maxUsdRaw > 100 ? 1000 : maxUsdRaw > 25 ? 200 : 50;

  const plotW = width - left - RIGHT;
  const plotH = height - TOP - BOTTOM;
  const x = (m: number) => left + (Math.min(maxMonths, Math.max(0, m)) / maxMonths) * plotW;
  const y = (u: number) => {
    const clamped = Math.max(MIN_USD, Math.min(maxUsd, u));
    return TOP + plotH - (Math.log(clamped / MIN_USD) / Math.log(maxUsd / MIN_USD)) * plotH;
  };

  const monthStep = narrow && maxMonths > 24 ? 12 : maxMonths <= 24 ? 6 : 12;
  const monthTicks: number[] = [];
  for (let m = 0; m <= maxMonths; m += monthStep) monthTicks.push(m);
  if (!monthTicks.includes(24) && maxMonths >= 24) monthTicks.push(24);
  monthTicks.sort((a, b) => a - b);

  const moneyTicks = [0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].filter(
    (v) => v >= MIN_USD && v <= maxUsd,
  );
  const drawnMoney = moneyTicks.filter((_, i) => i === 0 || i === moneyTicks.length - 1 || i % 2 === 0);

  const ordered = [...prepared].sort((a, b) => (a.slot === -1 ? -1 : b.slot === -1 ? 1 : 0));
  const subject = prepared.find((s) => s.slot === null);
  const peerCount = prepared.filter((s) => s.slot === -1).length;
  const anyClipped = prepared.some((s) => s.clipped);
  const anyStoppedInWindow = prepared.some((s) => s.slot === -1 && s.stopped && (s.endMonths ?? 0) <= maxMonths);

  return (
    <figure>
      <div className="key">
        {legend === "venture" ? (
          <>
            <span>
              <span className="key-line" />
              {subject?.name ?? "This venture"}
            </span>
            {peerCount > 0 && (
              <span>
                <span className="key-line g" />
                Look-alike startups{anyStoppedInWindow ? " (× closed or sold)" : ""}
              </span>
            )}
            <span className="s m">Log scale</span>
          </>
        ) : (
          <>
            {prepared
              .filter((s) => s.slot !== null && s.slot >= 0)
              .map((s) => (
                <Name key={s.id} slot={s.slot!}>
                  {s.name}
                </Name>
              ))}
            <span className="s m">Log scale</span>
          </>
        )}
      </div>

      <div ref={box}>
        <svg
          className="chart"
          width={width}
          height={height}
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-label={caption}
        >
        {drawnMoney.map((v) => (
          <g key={v}>
            <line x1={left} x2={width - RIGHT} y1={y(v)} y2={y(v)} stroke="var(--line)" strokeWidth={1} />
            <text x={left - 8} y={y(v) + 4} textAnchor="end">
              ${v}m
            </text>
          </g>
        ))}

        {monthTicks.map((m) => (
          <g key={m}>
            <line
              x1={x(m)}
              x2={x(m)}
              y1={TOP}
              y2={TOP + plotH}
              stroke={m === 24 ? "var(--edge)" : "var(--line)"}
              strokeDasharray={m === 24 ? "5 4" : undefined}
              strokeWidth={m === 24 ? 1.5 : 1}
            />
            <text x={x(m)} y={height - 22} textAnchor="middle" className={m === 24 ? "ink" : undefined}>
              {m}m
            </text>
          </g>
        ))}

        {guideMonth !== null && guideMonth !== 24 && (
          <line
            x1={x(guideMonth)}
            x2={x(guideMonth)}
            y1={TOP}
            y2={TOP + plotH}
            stroke="var(--ink)"
            strokeDasharray="3 3"
            strokeWidth={1.5}
          />
        )}

        {ordered.map((s) => {
          const isPeer = s.slot === -1;
          const stroke = isPeer ? "var(--ghost)" : s.slot === null ? "var(--ink)" : `var(--c${s.slot})`;
          const last = s.plotted.at(-1);
          const stopInWindow = isPeer && s.stopped && (s.endMonths ?? 0) <= maxMonths;
          const tip = last
            ? `${s.name}: ${fmtUsd(last[1])} at ${Math.round(last[0])} months${s.clipped ? " (continues later)" : ""}`
            : s.name;
          return (
            <g key={s.id}>
              <path
                d={stepPath(s.plotted, x, y)}
                fill="none"
                stroke={stroke}
                strokeWidth={isPeer ? 1.6 : 2.8}
                data-tip={tip}
              />
              {last && stopInWindow && (
                <text
                  x={x(last[0])}
                  y={y(last[1]) + 5}
                  textAnchor="middle"
                  aria-hidden="true"
                  data-tip={`${s.name}: closed or sold at ${Math.round(s.endMonths ?? last[0])} months`}
                >
                  ×
                </text>
              )}
              {last && !isPeer && (
                <g data-tip={tip}>
                  <Mark slot={s.slot} x={x(last[0])} y={y(last[1])} />
                </g>
              )}
            </g>
          );
        })}

          <text x={left + plotW / 2} y={height - 4} textAnchor="middle">
            Months since first Seed
          </text>
        </svg>
      </div>
      {anyClipped && (
        <p className="s m" style={{ marginTop: 4 }}>
          Chart stops at {maxMonths} months. See the table below for full known totals.
        </p>
      )}

      <details>
        <summary>Show chart as a table</summary>
        <table className="stack">
          <caption className="vh">{caption}</caption>
          <thead>
            <tr>
              <th scope="col">Venture</th>
              <th scope="col">Age shown (up to {maxMonths}m)</th>
              <th scope="col">Known raised in window</th>
            </tr>
          </thead>
          <tbody>
            {prepared.map((s) => {
              const last = s.plotted.at(-1);
              return (
                <tr key={s.id}>
                  <th scope="row">{s.name}</th>
                  <td data-l="Age">
                    {last ? `${Math.round(last[0])} months${s.clipped ? " (cutoff)" : ""}` : "No dated amount"}
                  </td>
                  <td data-l="Raised" className="amount">
                    {last ? fmtUsd(last[1]) : "Not known"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
