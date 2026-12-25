// On Compare each venture has a colour and a shape, so nobody has to rely on colour alone.
interface Props {
  slot: number | null;
  x: number;
  y: number;
  hollow?: boolean;
}

export function Mark({ slot, x, y, hollow = false }: Props) {
  const colour = slot === null ? "var(--ink)" : `var(--c${slot})`;
  const look = { fill: hollow ? "var(--bg)" : colour, stroke: hollow ? colour : "var(--bg)", strokeWidth: 2 };
  if (slot === 1) return <rect x={x - 5} y={y - 5} width={10} height={10} {...look} />;
  if (slot === 2) return <path d={`M${x} ${y - 7}L${x + 6.5} ${y + 5}H${x - 6.5}Z`} {...look} />;
  return <circle cx={x} cy={y} r={5.5} {...look} />;
}

/** A venture's colour and shape beside its name. */
export function Name({ slot, children }: { slot: number; children: React.ReactNode }) {
  return (
    <span className="nm">
      <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
        <Mark slot={slot} x={8} y={8} />
      </svg>
      {children}
    </span>
  );
}
