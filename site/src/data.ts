import raw from "./generated/site.json";
import type { ComparableVenture, RangeView, SeedEntry, SiteData } from "./types";

export const site = raw as unknown as SiteData;

export const allComparables: ComparableVenture[] = [...site.seeds, ...site.compare_peers];

export const seedById = (id: string): SeedEntry | undefined => site.seeds.find((s) => s.id === id);

export const comparableById = (id: string): ComparableVenture | undefined =>
  allComparables.find((v) => v.id === id);

export function fmtUsd(val: number): string {
  return val >= 10 ? `US$${val.toFixed(1)}m` : `US$${val.toFixed(2)}m`;
}

export function rangesOverlap(left: RangeView, right: RangeView): boolean {
  if (!left.shown || !right.shown) return false;
  return left.low_pct <= right.high_pct && right.low_pct <= left.high_pct;
}
