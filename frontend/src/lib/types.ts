// 与 FastAPI web.py 返回严格对齐（18-ADR：含 honest_frame / stance）。

export type Dir = "up" | "down" | "flat" | "NO_SIGNAL";
export type Horizon = "T+5" | "T+20";
export type SchoolId =
  | "austrian"
  | "monetarist"
  | "keynesian"
  | "rational_expectations";

/** 服务端单一真相源：18-ADR 诚实框文案。 */
export interface HonestFrame {
  not_advice: string;
  negative_value_warning: string;
  what_we_deliver: string;
  neutral_default: string;
  ref: string;
}

/** 学派(不)一致派生的呈现态——绝不声称 regime。双语：label(zh)/label_en。 */
export interface Stance {
  label: string;
  label_en?: string;
  no_clear_direction: boolean;
}

export interface HonestFrameI18n {
  en: HonestFrame;
  zh: HonestFrame;
}

export interface BiText {
  en: string;
  zh: string;
}
export interface GapRow {
  var: string;
  mean_abs_gap: number;
  max_abs_gap: number;
  unit: string;
  first_vintage: string;
  n: number;
}
/** "事后诸葛亮" · 当时 vs 修订 + 圆场。仅 GET、展示用、不取实时 LLM。 */
export interface ThenVsNowVerdict {
  school: SchoolId;
  verdict: Record<Horizon, { dir: Dir; range_pct: [number, number] | null }>;
  attribution_note?: string;
  reasoning?: string;
  failed?: boolean;
}
export interface ThenVsNowAnchor {
  date: string;
  event: string;
  label: string;
  ground_truth: { "T+5": string; "T+20": string };
  pass1_vintage: { is_unanimous: boolean; is_split: boolean;
    horizons: Record<Horizon, { direction: Dir; vote_counts: Record<string, number> }>;
    verdicts: ThenVsNowVerdict[]; };
  pass2_revised: { is_unanimous: boolean; is_split: boolean;
    horizons: Record<Horizon, { direction: Dir; vote_counts: Record<string, number> }>;
    verdicts: ThenVsNowVerdict[]; };
  vintage_meta: { n_vars_overridden: number; vars: string[];
    provenance: string; coverage_note: string };
  rationalizations: Partial<Record<SchoolId, string>>;
}
export interface ThenVsNowResp {
  anchors: Record<string, ThenVsNowAnchor>;
  honest_frame: HonestFrame;
  honest_frame_i18n?: HonestFrameI18n;
  is_advice: false;
  research_only: true;
  demo_note: BiText;
}

export interface GapResp {
  headline: BiText;
  tier_a: GapRow[];
  tier_b: GapRow[];
  tier_c: { var: string; unit: string; why_excluded: string }[];
  boundary: {
    red_line: BiText;
    coverage: BiText;
    power: BiText;
    no_cross: BiText;
    not_conflate: BiText;
  };
  research_only: true;
  is_advice: false;
}

export interface SnapshotMeta {
  as_of: string;
  label: string;
  event: string;
  ground_truth_t5: GroundTruthLeg | Record<string, never>;
  ground_truth_t20: GroundTruthLeg | Record<string, never>;
}

export interface GroundTruthLeg {
  dir: Dir;
  actual_pct: number;
}

export interface StateVar {
  id: string;
  name: string;
  value: number | null;
  school_relevance?: unknown;
}

export interface StructuralState {
  as_of: string;
  label: string;
  variables: StateVar[];
}

export interface HorizonForecast {
  direction: Dir;
  vote_counts: Record<string, number>;
  school_directions?: Record<string, Dir>;
}

export interface SchoolVerdict {
  school: SchoolId;
  verdict: Record<
    Horizon,
    { dir: Dir; range_pct?: [number, number]; range_bps?: [number, number] }
  >;
  top_signals: string[];
  historical_precedents?: string[];
  volatility_class?: string;
  attribution_note?: string;
  reasoning?: string;
  confidence?: number;
  failed?: boolean;
}

export interface Forecast {
  as_of: string;
  label: string;
  asset: string;
  n_valid_schools: number;
  is_unanimous: boolean;
  is_split: boolean;
  horizons: Record<Horizon, HorizonForecast>;
  verdicts: SchoolVerdict[];
  honest_frame: HonestFrame;
  honest_frame_i18n?: HonestFrameI18n;
  stance: Record<Horizon, Stance>;
  is_advice: false;
  ground_truth?: Record<Horizon, GroundTruthLeg> | Record<string, never>;
}

export interface EventModulationResp {
  as_of: string;
  event_text: string;
  honest_frame: HonestFrame;
  honest_frame_i18n?: HonestFrameI18n;
  stance: Record<Horizon, Stance>;
  is_advice: false;
  baseline: {
    horizons: Record<Horizon, HorizonForecast>;
    verdicts: SchoolVerdict[];
  };
  modulation: {
    structural_change_votes: number;
    aggregate_delta: Record<Horizon, number>;
    deltas: Array<{
      school: SchoolId;
      delta: Record<Horizon, { adjust_pct: number; reason: string }>;
      event_volatility_class?: string;
      failed?: boolean;
    }>;
  };
}

/**
 * 方向型多标的返回（fx/commodity/yield/bridge）——与 Forecast 同核心形状，
 * 仅多 target / current_* 等附加字段，verdict 可能是 range_bps 而非 range_pct。
 * 复用 Forecast 渲染即可。
 */
export type DirForecast = Forecast & {
  target?: string;
  current_spot?: number;
  current_price?: number;
  current_yield?: number;
  current_value?: number;
};

/** Fed funds 决议型——无 horizons，结构不同，单独渲染。 */
export interface RateForecast {
  as_of: string;
  label: string;
  target: string;
  current_fed_funds: number;
  taylor_implied: number;
  n_valid_schools: number;
  is_unanimous: boolean;
  is_split: boolean;
  aggregate_action: "hike" | "cut" | "hold" | string;
  aggregate_bps: number;
  vote_counts: Record<string, number>;
  verdicts: Array<{
    school: SchoolId;
    action: string;
    bps: number;
    next_fomc_horizon_days?: number;
    top_signals?: string[];
    attribution_note?: string;
    reasoning?: string;
    confidence?: number;
    failed?: boolean;
  }>;
  honest_frame: HonestFrame;
  honest_frame_i18n?: HonestFrameI18n;
  stance: { decision: Stance };
  is_advice: false;
}

export interface ConsultResp {
  school: SchoolId;
  school_label: string;
  answer: string;
  honest_frame: HonestFrame;
  honest_frame_i18n?: HonestFrameI18n;
  is_advice: false;
}
