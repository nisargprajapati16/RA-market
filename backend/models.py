"""Pydantic data models for the focused NIFTY 50 Naked Options Desk."""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field

Sentiment = Literal["Positive", "Negative", "Neutral"]
TrackStatus = Literal["OPEN", "TARGET_1_HIT", "TARGET_2_HIT", "STOP_LOSS_HIT", "EXPIRED_PROFIT", "EXPIRED_LOSS"]


class NewsItem(BaseModel):
    title: str
    source: str = ""
    published: str = ""
    link: str = ""
    sentiment: Sentiment = "Neutral"
    score: float = 0.0
    tags: List[str] = Field(default_factory=list)


class PillarAssessment(BaseModel):
    status: Sentiment = "Neutral"
    summary: str = "No major trigger detected"
    highlights: List[str] = Field(default_factory=list)


class StockAnalysis(BaseModel):
    symbol: str
    name: str
    sector: str
    last_price: Optional[float] = None
    change_pct: Optional[float] = None
    five_day_change_pct: Optional[float] = None
    volume_ratio: Optional[float] = None
    rsi_14: Optional[float] = None
    sentiment: Sentiment = "Neutral"
    score: float = 0.0
    bulk_order: PillarAssessment = Field(default_factory=PillarAssessment)
    major_changes: PillarAssessment = Field(default_factory=PillarAssessment)
    quarterly_results: PillarAssessment = Field(default_factory=PillarAssessment)
    headlines: List[NewsItem] = Field(default_factory=list)


class FactorScore(BaseModel):
    name: str
    score: float  # 0 to 100
    signal: Sentiment
    detail: str


class DecisionEvidence(BaseModel):
    headline: str
    summary: str
    factors: List[FactorScore] = Field(default_factory=list)
    technical_snapshot: Dict[str, str] = Field(default_factory=dict)
    catalysts: List[str] = Field(default_factory=list)
    invalidation_rule: str = ""
    risk_notes: List[str] = Field(default_factory=list)
    news: List[NewsItem] = Field(default_factory=list)


class Agent1Nifty50Output(BaseModel):
    agent_id: str = "agent_1"
    agent_name: str = "Nifty 50 Constituents Scanner"
    sentiment: Sentiment = "Neutral"
    score: float = 0.0
    positive_count: int = 0
    negative_count: int = 0
    neutral_count: int = 0
    summary: str = ""
    stocks: List[StockAnalysis] = Field(default_factory=list)


class GlobalMarketQuote(BaseModel):
    ticker: str
    name: str
    region: str
    price: Optional[float] = None
    change_pct: Optional[float] = None
    impact_on_india: Sentiment = "Neutral"
    impact_sectors: str = ""


class GlobalNewsImpact(BaseModel):
    title: str
    source: str = ""
    published: str = ""
    link: str = ""
    sentiment: Sentiment = "Neutral"
    affected_sectors: List[str] = Field(default_factory=list)
    affected_stocks: List[str] = Field(default_factory=list)
    impact_note: str = ""


class CommodityDetail(BaseModel):
    ticker: str
    name: str
    category: Literal["gold", "crude"]
    unit: str
    price: Optional[float] = None
    change_pct: Optional[float] = None
    five_day_change_pct: Optional[float] = None
    rsi_14: Optional[float] = None
    volume_ratio: Optional[float] = None
    flow_signal: str = "Balanced"
    commodity_sentiment: Sentiment = "Neutral"
    india_equity_impact: Sentiment = "Neutral"
    impact_rationale: str = ""
    affected_stocks: List[str] = Field(default_factory=list)
    news: List[NewsItem] = Field(default_factory=list)


class Agent2MacroOutput(BaseModel):
    agent_id: str = "agent_2"
    agent_name: str = "Global Macro, Gold & Crude Oil Analyst"
    global_sentiment: Sentiment = "Neutral"
    global_score: float = 0.0
    global_summary: str = ""
    global_markets: List[GlobalMarketQuote] = Field(default_factory=list)
    news_impacts: List[GlobalNewsImpact] = Field(default_factory=list)
    sector_bias: Dict[str, Sentiment] = Field(default_factory=dict)
    commodities_sentiment: Sentiment = "Neutral"
    commodities_score: float = 0.0
    gold_sentiment: Sentiment = "Neutral"
    crude_sentiment: Sentiment = "Neutral"
    commodities_summary: str = ""
    commodities: List[CommodityDetail] = Field(default_factory=list)


class IndicatorSignal(BaseModel):
    name: str
    value: str
    signal: Sentiment
    detail: str


class CandlePoint(BaseModel):
    time: str
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0
    ema20: Optional[float] = None
    ema50: Optional[float] = None


class PivotLevels(BaseModel):
    pivot: float = 0.0
    bc: float = 0.0
    tc: float = 0.0
    cpr_width_pct: float = 0.0
    cpr_type: str = "Average"
    r1: float = 0.0
    r2: float = 0.0
    r3: float = 0.0
    s1: float = 0.0
    s2: float = 0.0
    s3: float = 0.0
    pdh: float = 0.0
    pdl: float = 0.0
    pdc: float = 0.0


class IndexTechnicalReport(BaseModel):
    index_name: str = "NIFTY 50"
    symbol: str = "^NSEI"
    spot_price: float = 0.0
    change_pct: float = 0.0
    sentiment: Sentiment = "Neutral"
    score: float = 0.0
    trend_strength: str = "Moderate"
    atr_14: float = 0.0
    atr_pct: float = 0.0
    indicators: List[IndicatorSignal] = Field(default_factory=list)
    intraday_summary: str = ""
    chart_data: List[CandlePoint] = Field(default_factory=list)
    intraday_15m_sentiment: Sentiment = "Neutral"
    intraday_15m_score: float = 0.0
    intraday_15m_indicators: List[IndicatorSignal] = Field(default_factory=list)
    intraday_15m_patterns: List[str] = Field(default_factory=list)
    chart_data_15m: List[CandlePoint] = Field(default_factory=list)


class IndexPriceActionReport(BaseModel):
    index_name: str = "NIFTY 50"
    spot_price: float = 0.0
    sentiment: Sentiment = "Neutral"
    score: float = 0.0
    market_structure: str = "Consolidation"
    gap_context: str = "Flat"
    candlestick_patterns: List[str] = Field(default_factory=list)
    key_supports: List[float] = Field(default_factory=list)
    key_resistances: List[float] = Field(default_factory=list)
    pivots: PivotLevels = Field(default_factory=PivotLevels)
    setup_notes: List[str] = Field(default_factory=list)


class OptionChainSnapshot(BaseModel):
    source: str = "Estimated (Black-Scholes + VIX)"
    expiry: str = ""
    pcr: Optional[float] = None
    max_pain: Optional[float] = None
    highest_call_oi_strike: Optional[int] = None
    highest_put_oi_strike: Optional[int] = None
    atm_iv: Optional[float] = None


class NiftyOptionCall(BaseModel):
    id: str = ""
    index_name: Literal["NIFTY"] = "NIFTY"
    trade_possible: bool = True
    action: Literal["BUY CALL (CE)", "BUY PUT (PE)", "ENJOY DAY OFF"]
    option_type: Literal["CE", "PE"]
    strike_price: int
    expiry: str
    lot_size: int = 75
    spot_price: float
    spot_trigger: str
    entry_price: float
    entry_zone: str
    stop_loss: float
    spot_stop_loss: float
    spot_target_1: float = 0.0
    spot_target_2: float = 0.0
    target_1: float
    target_2: float
    risk_reward: str
    confidence: float
    pricing_source: str = "Estimated"
    market_regime: str = ""
    india_vix: Optional[float] = None
    rationale: List[str] = Field(default_factory=list)
    risk_warnings: List[str] = Field(default_factory=list)
    agent_votes: Dict[str, Sentiment] = Field(default_factory=dict)
    option_chain: OptionChainSnapshot = Field(default_factory=OptionChainSnapshot)
    morning_checklist: List[str] = Field(default_factory=list)
    decision_details: DecisionEvidence
    disclaimer: str = (
        "Algorithmic pre-market research for educational and analytical purposes only. "
        "Not SEBI-registered investment advice. Naked option buying carries high risk; "
        "verify live bid-ask spreads, 9:15–9:25 AM opening range, and position sizing."
    )


class TrackedCallRecord(BaseModel):
    id: str
    run_id: str
    trade_date: str
    created_at_ist: str
    symbol: str
    action: str
    direction: str
    entry_price: float
    stop_loss: float
    target_1: float
    target_2: float
    spot_entry: Optional[float] = None
    spot_sl: Optional[float] = None
    spot_t1: Optional[float] = None
    spot_t2: Optional[float] = None
    expiry: Optional[str] = None
    confidence: float
    status: TrackStatus
    last_checked_ist: str
    current_price: Optional[float] = None
    highest_since_call: Optional[float] = None
    lowest_since_call: Optional[float] = None
    pnl_pct: Optional[float] = None
    outcome_note: str = ""
    decision_details: Optional[DecisionEvidence] = None


class TrackRecordSummary(BaseModel):
    last_verified_ist: str
    total_calls: int = 0
    evaluated_calls: int = 0
    open_calls: int = 0
    target_1_hits: int = 0
    target_2_hits: int = 0
    stop_loss_hits: int = 0
    wins: int = 0
    losses: int = 0
    win_rate_pct: Optional[float] = None
    avg_pnl_pct: Optional[float] = None
    newly_resolved_count: int = 0
    newly_resolved_notes: List[str] = Field(default_factory=list)
    records: List[TrackedCallRecord] = Field(default_factory=list)


class FullAnalysisReport(BaseModel):
    run_id: str
    generated_at_ist: str
    duration_seconds: float
    market_session: str
    agent1_nifty50: Agent1Nifty50Output
    agent2_macro: Agent2MacroOutput
    agent3_technicals: IndexTechnicalReport
    agent4_price_action: IndexPriceActionReport
    agent5_option_call: NiftyOptionCall
    track_record: TrackRecordSummary
