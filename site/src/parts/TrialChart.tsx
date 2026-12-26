import { site } from "../data";
import { useNarrow } from "../useNarrow";

const ROW_H = 38;
const TOP = 26;
const BOTTOM = 48;

/** Horizontal interval chart of all six tested methods, with folded table. */
export function TrialChart() {
  const narrow = useNarrow();
  const width = narrow ? 390 : 680;
  const left = narrow ? 178 : 198;
  const right = narrow ? 54 : 110;
  const rows = site.method.rows;
  const height = TOP + rows.length * ROW_H + BOTTOM;
  const plotW = width - left - right;
  const minVal = -4;
  const maxVal = 10;
  const x = (v: number) => left + ((Math.max(minVal, Math.min(maxVal, v)) - minVal) / (maxVal - minVal)) * plotW;
  const ticks = narrow ? [-4, 0, 4, 8] : [-4, -2, 0, 2, 4, 6, 8, 10];

  return (
    <figure>
      <svg
        className="chart"
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Crunchbase 2010 to 2011 Brier score gain over plain average for all six methods, with 90 percent range and calibration count."
      >
        {ticks.map((t) => (
          <g key={t}>
            <line
              x1={x(t)}
              x2={x(t)}
              y1={TOP - 6}
              y2={TOP + rows.length * ROW_H}
              stroke={t === 0 ? "var(--edge)" : "var(--line)"}
              strokeDasharray={t === 0 ? "4 3" : undefined}
              strokeWidth={t === 0 ? 1.5 : 1}
            />
            <text x={x(t)} y={height - 24} textAnchor="middle">
              {t > 0 ? `+${t}%` : `${t}%`}
            </text>
          </g>
        ))}

        <text x={width - right + 8} y={TOP - 10} textAnchor="start">
          {narrow ? "Hit" : "Ranges hit"}
        </text>

        {rows.map((row, idx) => {
          const cy = TOP + idx * ROW_H + ROW_H / 2;
          const g = row.cb.vs_average;
          const cal = row.cb.calibration;
          const isWinner = row.id === site.method.winner;
          const tip = `${row.label}: ${g.gain_pct > 0 ? "+" : ""}${g.gain_pct}% (${g.low_pct}% to ${g.high_pct}%), ${cal.groups_inside}/${cal.groups_total} groups inside range`;
          return (
            <g key={row.id} data-tip={tip}>
              <text x={left - 8} y={cy + 4} textAnchor="end" className={isWinner ? "ink" : undefined}>
                {row.label}
              </text>
              <line x1={x(g.low_pct)} x2={x(g.high_pct)} y1={cy} y2={cy} stroke="var(--ink)" strokeWidth={2.5} />
              <circle
                cx={x(g.gain_pct)}
                cy={cy}
                r={5}
                fill={isWinner ? "var(--ink)" : "var(--bg)"}
                stroke="var(--ink)"
                strokeWidth={2}
              />
              <text x={width - right + 8} y={cy + 4} textAnchor="start">
                {cal.groups_inside}/{cal.groups_total}
              </text>
            </g>
          );
        })}

        <text x={left + plotW / 2} y={height - 6} textAnchor="middle">
          {narrow ? "Lower error (higher is better)" : "Lower error than plain average (higher is better)"}
        </text>
      </svg>

      <details>
        <summary>Show method test table</summary>
        <table className="stack">
          <caption className="vh">Walk-forward scores on both funding files</caption>
          <thead>
            <tr>
              <th scope="col">Method</th>
              <th scope="col">Crunchbase gain</th>
              <th scope="col">Ranges hit</th>
              <th scope="col">AI gain ({site.method.ai_raises} raises)</th>
              <th scope="col">AI ranges hit</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <th scope="row">{row.label}</th>
                <td data-l="Crunchbase">
                  {row.cb.vs_average.gain_pct > 0 ? "+" : ""}
                  {row.cb.vs_average.gain_pct}% ({row.cb.vs_average.low_pct}% to {row.cb.vs_average.high_pct}%)
                </td>
                <td data-l="CB ranges hit">
                  {row.cb.calibration.groups_inside}/{row.cb.calibration.groups_total}
                </td>
                <td data-l="AI file">
                  {row.ai.vs_average.gain_pct > 0 ? "+" : ""}
                  {row.ai.vs_average.gain_pct}%
                </td>
                <td data-l="AI ranges hit">
                  {row.ai.calibration.groups_inside}/{row.ai.calibration.groups_total}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
