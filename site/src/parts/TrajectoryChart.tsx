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

const WIDTH = 680;
const HEIGHT = 320;
const LEFT = 62;
const RIGHT = 20;
const TOP = 16;
const BOTTOM = 40;
const MIN_USD = 0.25;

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

function fmtUsd(val: number): string {
  return val >= 10 ? `US$${val.toFixed(1)}m` : `US$${val.toFixed(2)}m`;
}

/** Log-scale cumulative money raised vs months since Seed, with a folded table version. */
export function TrajectoryChart({ series, caption, guideMonth = null, legend = "venture" }: Props) {
  const allPts = series.flatMap((s) => s.curve);
  const maxMonthRaw = Math.max(24, ...allPts.map(([m]) => m), guideMonth ?? 0);
  const maxMonths = Math.min(48, Math.ceil(maxMonthRaw / 6) * 6);
  const maxUsdRaw = Math.max(10, ...allPts.map(([, u]) => u));
  const maxUsd = maxUsdRaw > 100 ? 1000 : maxUsdRaw > 25 ? 200 : 50;

  const plotW = WIDTH - LEFT - RIGHT;
  const plotH = HEIGHT - TOP - BOTTOM;
  const x = (m: number) => LEFT + (Math.min(maxMonths, Math.max(0, m)) / maxMonths) * plotW;
  const y = (u: number) => {
    const clamped = Math.max(MIN_USD, Math.min(maxUsd, u));
    return TOP + plotH - (Math.log(clamped / MIN_USD) / Math.log(maxUsd / MIN_USD)) * plotH;
  };

  const monthTicks: number[] = [];
  for (let m = 0; m <= maxMonths; m += maxMonths <= 24 ? 6 : 12) monthTicks.push(m);
  if (!monthTicks.includes(24) && maxMonths >= 24) monthTicks.push(24);
  monthTicks.sort((a, b) => a - b);

  const moneyTicks = [0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].filter(
    (v) => v >= MIN_USD && v <= maxUsd,
  );
  const drawnMoney = moneyTicks.filter((_, i) => i === 0 || i === moneyTicks.length - 1 || i % 2 === 0);

  const ordered = [...series].sort((a, b) => (a.slot === -1 ? -1 : b.slot === -1 ? 1 : 0));
  const subject = series.find((s) => s.slot === null);

  return (
    <figure>
      <div className="key">
        {legend === "venture" ? (
          <>
            <span>
              <span className="key-line" />
              {subject?.name ?? "This venture"}
            </span>
            <span>
              <span className="key-line g" />
              Look-alike Venture Histories startups
            </span>
          </>
        ) : (
          series
            .filter((s) => s.slot !== null && s.slot >= 0)
            .map((s) => <Name key={s.id} slot={s.slot!}>{s.name}</Name>)
        )}
      </div>

      <svg
        className="chart"
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={caption}
      >
        {drawnMoney.map((v) => (
          <g key={v}>
            <line x1={LEFT} x2={WIDTH - RIGHT} y1={y(v)} y2={y(v)} stroke="var(--line)" strokeWidth={1} />
            <text x={LEFT - 8} y={y(v) + 4} textAnchor="end">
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
            <text x={x(m)} y={HEIGHT - 14} textAnchor="middle" className={m === 24 ? "ink" : undefined}>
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
          const last = s.curve.at(-1);
          return (
            <g key={s.id}>
              <path
                d={stepPath(s.curve, x, y)}
                fill="none"
                stroke={stroke}
                strokeWidth={isPeer ? 1.6 : 2.8}
                data-tip={last ? `${s.name}: ${fmtUsd(last[1])} by ${Math.round(last[0])} months` : s.name}
              />
              {last && isPeer && s.stopped && (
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
                <g data-tip={`${s.name}: ${fmtUsd(last[1])} by ${Math.round(last[0])} months`}>
                  <Mark slot={s.slot} x={x(last[0])} y={y(last[1])} />
                </g>
              )}
            </g>
          );
        })}

        <text x={LEFT + plotW / 2} y={HEIGHT - 1} textAnchor="middle">
          Months since first Seed
        </text>
      </svg>

      <details>
        <summary>Show chart as a table</summary>
        <table className="stack">
          <caption className="vh">{caption}</caption>
          <thead>
            <tr>
              <th scope="col">Venture</th>
              <th scope="col">Latest plotted age</th>
              <th scope="col">Known raised (US$)</th>
            </tr>
          </thead>
          <tbody>
            {series.map((s) => {
              const last = s.curve.at(-1);
              return (
                <tr key={s.id}>
                  <th scope="row">{s.name}</th>
                  <td data-l="Age">{last ? `${Math.round(last[0])} months` : "No dated amount"}</td>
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
