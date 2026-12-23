export type Sentiment = "Positive" | "Negative" | "Neutral";
export type TrackStatus =
  | "OPEN"
  | "TARGET_1_HIT"
  | "TARGET_2_HIT"
  | "STOP_LOSS_HIT"
  | "EXPIRED_PROFIT"
  | "EXPIRED_LOSS";

export interface NewsItem {
  title: string;
  source: string;
  published: string;
  link: string;
  sentiment: Sentiment;
  score: number;
  tags: string[];
}

export interface PillarAssessment {
  status: Sentiment;
  summary: string;
  highlights: string[];
}

export interface StockAnalysis {
  symbol: string;
  name: string;
  sector: string;
  weight_hint?: string | null;
  last_price?: number | null;
  change_pct?: number | null;
  five_day_change_pct?: number | null;
  volume_ratio?: number | null;
  rsi_14?: number | null;
  sentiment: Sentiment;
  score: number;
  bulk_order: PillarAssessment;
  major_changes: PillarAssessment;
  quarterly_results: PillarAssessment;
  headlines: NewsItem[];
}

export interface FactorScore {
  name: string;
  score: number;
  signal: Sentiment;
  detail: string;
}

export interface DecisionEvidence {
  headline: string;
  summary: string;
  factors: FactorScore[];
  technical_snapshot: Record<string, string>;
  catalysts: string[];
  invalidation_rule: string;
  risk_notes: string[];
  news: NewsItem[];
}

export interface Agent1Nifty50Output {
  agent_id: string;
  agent_name: string;
  sentiment: Sentiment;
  score: number;
  positive_count: number;
  negative_count: number;
  neutral_count: number;
  summary: string;
  stocks: StockAnalysis[];
}

export interface GlobalMarketQuote {
  ticker: string;
  name: string;
  region: string;
  price?: number | null;
  change_pct?: number | null;
  impact_on_india: Sentiment;
  impact_sectors: string;
}

export interface GlobalNewsImpact {
  title: string;
  source: string;
  published: string;
  link: string;
  sentiment: Sentiment;
  affected_sectors: string[];
  affected_stocks: string[];
  impact_note: string;
}

export interface CommodityDetail {
  ticker: string;
  name: string;
  category: "gold" | "crude";
  unit: string;
  price?: number | null;
  change_pct?: number | null;
  five_day_change_pct?: number | null;
  rsi_14?: number | null;
  volume_ratio?: number | null;
  flow_signal: string;
  commodity_sentiment: Sentiment;
  india_equity_impact: Sentiment;
  impact_rationale: string;
  affected_stocks: string[];
  news: NewsItem[];
}

export interface Agent2MacroOutput {
  agent_id: string;
  agent_name: string;
  global_sentiment: Sentiment;
  global_score: number;
  global_summary: string;
  global_markets: GlobalMarketQuote[];
  news_impacts: GlobalNewsImpact[];
  sector_bias: Record<string, Sentiment>;
  commodities_sentiment: Sentiment;
  commodities_score: number;
  gold_sentiment: Sentiment;
  crude_sentiment: Sentiment;
  commodities_summary: string;
  commodities: CommodityDetail[];
}

export interface IndicatorSignal {
  name: string;
  value: string;
  signal: Sentiment;
  detail: string;
}

export interface CandlePoint {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  ema20?: number | null;
  ema50?: number | null;
}

export interface PivotLevels {
  pivot: number;
  bc: number;
  tc: number;
  cpr_width_pct: number;
  cpr_type: string;
  r1: number;
  r2: number;
  r3: number;
  s1: number;
  s2: number;
  s3: number;
  pdh: number;
  pdl: number;
  pdc: number;
}

export interface IndexTechnicalReport {
  index_name: string;
  symbol: string;
  spot_price: number;
  change_pct: number;
  sentiment: Sentiment;
  score: number;
  trend_strength: string;
  atr_14: number;
  atr_pct: number;
  indicators: IndicatorSignal[];
  intraday_summary: string;
  chart_data: CandlePoint[];
  intraday_15m_sentiment: Sentiment;
  intraday_15m_score: number;
  intraday_15m_indicators: IndicatorSignal[];
  intraday_15m_patterns: string[];
  chart_data_15m: CandlePoint[];
}

export interface IndexPriceActionReport {
  index_name: string;
  spot_price: number;
  sentiment: Sentiment;
  score: number;
  market_structure: string;
  gap_context: string;
  candlestick_patterns: string[];
  key_supports: number[];
  key_resistances: number[];
  pivots: PivotLevels;
  setup_notes: string[];
}

export interface OptionChainSnapshot {
  source: string;
  expiry: string;
  pcr?: number | null;
  max_pain?: number | null;
  highest_call_oi_strike?: number | null;
  highest_put_oi_strike?: number | null;
  atm_iv?: number | null;
}

export interface NiftyOptionCall {
  id: string;
  index_name: "NIFTY";
  trade_possible: boolean;
  action: "BUY CALL (CE)" | "BUY PUT (PE)" | "ENJOY DAY OFF";
  option_type: "CE" | "PE";
  strike_price: number;
  expiry: string;
  lot_size: number;
  spot_price: number;
  spot_trigger: string;
  entry_price: number;
  entry_zone: string;
  stop_loss: number;
  spot_stop_loss: number;
  spot_target_1: number;
  spot_target_2: number;
  target_1: number;
  target_2: number;
  risk_reward: string;
  confidence: number;
  pricing_source: string;
  market_regime: string;
  india_vix?: number | null;
  rationale: string[];
  risk_warnings: string[];
  agent_votes: Record<string, Sentiment>;
  option_chain: OptionChainSnapshot;
  morning_checklist: string[];
  decision_details: DecisionEvidence;
  disclaimer: string;
}

export interface TrackedCallRecord {
  id: string;
  run_id: string;
  trade_date: string;
  created_at_ist: string;
  symbol: string;
  action: string;
  direction: string;
  entry_price: number;
  stop_loss: number;
  target_1: number;
  target_2: number;
  spot_entry?: number | null;
  spot_sl?: number | null;
  spot_t1?: number | null;
  spot_t2?: number | null;
  expiry?: string | null;
  confidence: number;
  status: TrackStatus;
  last_checked_ist: string;
  current_price?: number | null;
  highest_since_call?: number | null;
  lowest_since_call?: number | null;
  pnl_pct?: number | null;
  outcome_note: string;
  decision_details?: DecisionEvidence | null;
}

export interface TrackRecordSummary {
  last_verified_ist: string;
  total_calls: number;
  evaluated_calls: number;
  open_calls: number;
  target_1_hits: number;
  target_2_hits: number;
  stop_loss_hits: number;
  wins: number;
  losses: number;
  win_rate_pct?: number | null;
  avg_pnl_pct?: number | null;
  newly_resolved_count: number;
  newly_resolved_notes: string[];
  records: TrackedCallRecord[];
}

export interface FullAnalysisReport {
  run_id: string;
  generated_at_ist: string;
  duration_seconds: number;
  market_session: string;
  agent1_nifty50: Agent1Nifty50Output;
  agent2_macro: Agent2MacroOutput;
  agent3_technicals: IndexTechnicalReport;
  agent4_price_action: IndexPriceActionReport;
  agent5_option_call: NiftyOptionCall;
  track_record: TrackRecordSummary;
}

export interface AgentProgressState {
  agent_id: string;
  label: string;
  role: string;
  status: "idle" | "running" | "completed" | "error";
  progress: number;
  message: string;
}

export interface DetailsModalPayload {
  title: string;
  subtitle: string;
  badgeText: string;
  entry: string;
  stopLoss: string;
  target1: string;
  target2: string;
  riskReward?: string;
  confidence?: number;
  evidence: DecisionEvidence;
}
