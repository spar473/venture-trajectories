import { site } from "../data";
import type { RangeView } from "../types";

interface Props {
  range: RangeView;
  showTicks?: boolean;
  colour?: string;
}

/** Horizontal interval bar on a fixed 0 to scale_max scale across the whole site. */
export function RangeBar({ range, showTicks = false, colour = "var(--ink)" }: Props) {
  if (!range.shown) {
    return <span className="rnone">{range.reason}</span>;
  }
  const max = site.scale_max;
  const left = Math.max(0, Math.min(100, (range.low_pct / max) * 100));
  const width = Math.max(2, Math.min(100 - left, ((range.high_pct - range.low_pct) / max) * 100));
  const mid = max / 2;
  return (
    <div className="rbar">
      <div className="rbar-line">
        <span className="rtrack" role="img" aria-label={`${range.label} on a 0 to ${max} scale`}>
          <span className="rfill" style={{ left: `${left}%`, width: `${width}%`, background: colour }} />
        </span>
        <span className="rlabel">{range.label}</span>
      </div>
      {showTicks && (
        <div className="rticks" aria-hidden="true">
          <span>0</span>
          <span>{mid}</span>
          <span>{max} in 100</span>
        </div>
      )}
    </div>
  );
}
