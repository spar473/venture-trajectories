export type RangeView =
  | {
      shown: true;
      low_pct: number;
      high_pct: number;
      group_size: number;
      label: string;
      text: string;
    }
  | {
      shown: false;
      reason_code: string;
      reason: string;
      group_size?: number;
    };

export interface LookAlikeItem {
  id: string;
  name: string;
  industry: string;
  raised_usd_m: number;
  ratio: number;
  group: "raised_series_a" | "still_going" | "closed_or_sold";
  at_24m: string;
  later: string;
  venture_histories_url: string;
}

export interface PeerCurve extends LookAlikeItem {
  curve: [number, number][];
  end_months: number;
  stopped: boolean;
}

export interface LookAlikes {
  eligible: boolean;
  reason: string | null;
  age_months: number | null;
  own_usd_m: number | null;
  total: number;
  too_few?: boolean;
  groups: {
    raised_series_a: LookAlikeItem[];
    still_going: LookAlikeItem[];
    closed_or_sold: LookAlikeItem[];
  };
}

export interface CompareAge {
  reached: boolean;
  age_months: number;
  raised_usd_m: number | null;
  raised_text: string;
  look_alike_count: number | null;
  gap_text: string;
  range: RangeView;
}

export interface ComparableVenture {
  id: string;
  name: string;
  industry: string;
  seed_date: string;
  seed_size_text: string;
  age_months: number;
  venture_histories_url: string;
  curve: [number, number][];
  compare_ages: Record<"6" | "12" | "24" | "today", CompareAge>;
}

export interface SeedEntry extends ComparableVenture {
  what: string;
  place: string;
  seed_date_words: string;
  seed_usd_m: number | null;
  age_words: string;
  is_ai: boolean;
  ai_reason: string;
  ai_source_url: string;
  range: RangeView;
  look_alikes: LookAlikes;
  peer_curves: PeerCurve[];
}

export interface PastSeed {
  id: string;
  name: string;
  reason: string;
  status: string;
  venture_histories_url: string;
}

export interface ComparePeer extends ComparableVenture {
  status: string;
}

export interface SliderData {
  sizes_usd_m: number[];
  ages_months: number[];
  note: string;
  cells: Record<string, RangeView[]>;
}

export interface RecordEntry {
  id: string;
  venture_id: string;
  venture_name: string;
  recorded_on: string;
  facts_as_of: string;
  check_after: string;
  seed_date: string;
  seed_usd_m: number;
  age_months: number;
  method: string;
  group_size: number;
  low_pct: number;
  high_pct: number;
  text: string;
  outcome: string | null;
  checked_on: string | null;
  prev_hash: string;
  entry_hash: string;
}

export interface MethodSlice {
  n: number;
  raises: number;
  judgable: boolean;
  gain_pct: number;
  low_pct: number;
  high_pct: number;
}

export interface MethodMetrics {
  brier: number;
  vs_average: { gain_pct: number; low_pct: number; high_pct: number };
  calibration: { groups_inside: number; groups_total: number; coverage: number };
  by_year: Record<string, MethodSlice>;
  non_us: MethodSlice;
}

export interface MethodRow {
  id: string;
  label: string;
  cb: MethodMetrics;
  ai: MethodMetrics;
}

export interface MethodDecision {
  method: string;
  passed: boolean;
  beats_average: boolean;
  honest_ranges: boolean;
  holds_both_files: boolean;
  replaced_winner: boolean;
}

export interface TrajectoryStep {
  feature: string;
  kept: boolean;
  reason?: string;
  val_brier_before?: number;
  val_brier_after?: number;
}

export interface SiteData {
  facts_as_of: string;
  dataset_years: string;
  dataset_credit: string;
  vh_commit: string;
  startup_count: number;
  scale_max: number;
  caution: string;
  method_winner: string;
  method_label: string;
  industries: string[];
  seeds: SeedEntry[];
  past_seeds: PastSeed[];
  compare_peers: ComparePeer[];
  slider: SliderData;
  record: {
    any_checked: boolean;
    status_text: string;
    entries: RecordEntry[];
  };
  method: {
    winner: string;
    winner_label: string;
    cb_n: number;
    cb_raises: number;
    ai_n: number;
    ai_raises: number;
    rows: MethodRow[];
    decisions: MethodDecision[];
    steps_cb: TrajectoryStep[];
    steps_ai: TrajectoryStep[];
  };
  issues_url: string;
}
