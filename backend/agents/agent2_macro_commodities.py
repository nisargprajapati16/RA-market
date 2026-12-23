"""Agent 2: Unified Global Macro, Cross-Market News, Gold & Crude Oil Flow Analyst."""

import asyncio
from typing import Awaitable, Callable, Dict, List
from backend.config import COMMODITY_TICKERS, GLOBAL_TICKERS, SECTOR_STOCKS
from backend.models import (
    Agent2MacroOutput,
    CommodityDetail,
    GlobalMarketQuote,
    GlobalNewsImpact,
    Sentiment,
)
from backend.services.market_data import MarketDataStore
from backend.services.news_scraper import NewsScraper, _dedupe_news
from backend.services.sentiment_nlp import sentiment_from_score

ProgressFn = Callable[[str, str, int, str], Awaitable[None]]

GLOBAL_QUERIES = [
    "US Fed interest rate Wall Street S&P 500 Nasdaq India stock market",
    "GIFT Nifty global cues Asian markets FII flows Indian equities",
    "US tariff trade war IT spending Accenture Infosys TCS USFDA pharma",
    "China stimulus steel aluminium global banking yields",
]

KEYWORD_SECTOR_MAP: List[tuple[List[str], str, str]] = [
    (["nasdaq", "tech", "ai ", "accenture", "it spending", "software", "cloud"], "IT", "US Tech/IT demand cue"),
    (["fed", "powell", "treasury", "yield", "fii", "rate cut", "rate hike", "rbi", "banking"], "Banking", "Rate & FII liquidity impact"),
    (["usfda", "fda", "pharma", "drug", "healthcare"], "Pharma", "US regulatory / export cue"),
    (["china", "steel", "aluminium", "copper", "metal", "stimulus"], "Metals & Mining", "Global commodity & China demand"),
    (["auto", "ev ", "tariff", "europe", "export"], "Auto", "Global trade & auto export cue"),
    (["oil", "opec", "energy", "refining", "gas"], "Oil & Gas", "Energy & refining margin cue"),
]


def _classify_market_impact(ticker: str, chg_pct: float | None) -> tuple[Sentiment, float]:
    if chg_pct is None:
        return "Neutral", 0.0
    if ticker in ("^TNX", "DX-Y.NYB", "INR=X", "^INDIAVIX"):
        if ticker == "^INDIAVIX":
            if chg_pct >= 4.0:
                return "Negative", -18.0
            if chg_pct <= -4.0:
                return "Positive", 12.0
            return "Neutral", 0.0
        inv = -chg_pct
        if inv >= 0.4:
            return "Positive", min(20.0, inv * 14.0)
        if inv <= -0.4:
            return "Negative", max(-20.0, inv * 14.0)
        return "Neutral", 0.0
    if chg_pct >= 0.35:
        return "Positive", min(25.0, chg_pct * 15.0)
    if chg_pct <= -0.35:
        return "Negative", max(-25.0, chg_pct * 15.0)
    return "Neutral", 0.0


def _detect_flow(chg_1d: float | None, chg_5d: float | None, vol_ratio: float | None) -> tuple[str, Sentiment, float]:
    c1, c5, vr = chg_1d or 0.0, chg_5d or 0.0, vol_ratio or 1.0
    mom = c1 * 18.0 + c5 * 5.0
    if vr >= 1.3:
        mom *= 1.2
    if mom >= 30:
        return "Strong Buying / Breakout", "Positive", min(100.0, mom)
    if mom >= 10:
        return "Moderate Buying", "Positive", mom
    if mom <= -30:
        return "Heavy Sell-off", "Negative", max(-100.0, mom)
    if mom <= -10:
        return "Moderate Sell-off", "Negative", mom
    return "Range-bound / Balanced", "Neutral", mom


async def run_agent2_macro_commodities(
    market_data: MarketDataStore,
    scraper: NewsScraper,
    emit: ProgressFn,
) -> Agent2MacroOutput:
    await emit("agent_2", "running", 12, "Analyzing US/Asian indices, FX, VIX, Gold & Crude Oil...")

    g_tasks = [scraper.fetch_google_news(q, when="3d", limit=5) for q in GLOBAL_QUERIES]
    gold_task = scraper.fetch_google_news("gold price COMEX MCX buying sell-off central bank safe haven", when="3d", limit=6)
    crude_task = scraper.fetch_google_news("crude oil Brent WTI OPEC supply geopolitical price surge fall", when="3d", limit=6)

    fetched = await asyncio.gather(*g_tasks, gold_task, crude_task)
    global_merged = _dedupe_news([i for sub in fetched[:4] for i in sub], limit=16)
    gold_news, crude_news = fetched[4], fetched[5]

    await emit("agent_2", "running", 60, "Mapping global macro & Gold/Crude flows to Indian sectors...")

    global_quotes: List[GlobalMarketQuote] = []
    market_scores: List[float] = []
    for ticker, meta in GLOBAL_TICKERS.items():
        snap = market_data.get_ticker_snapshot(market_data.global_dfs.get(ticker))
        imp, sc = _classify_market_impact(ticker, snap["change_pct"])
        market_scores.append(sc)
        global_quotes.append(
            GlobalMarketQuote(
                ticker=ticker,
                name=meta["name"],
                region=meta["region"],
                price=snap["price"],
                change_pct=snap["change_pct"],
                impact_on_india=imp,
                impact_sectors=meta["impact_sectors"],
            )
        )

    impacts: List[GlobalNewsImpact] = []
    sector_scores: Dict[str, List[float]] = {k: [] for k in ["IT", "Banking", "Pharma", "Metals & Mining", "Auto", "Oil & Gas"]}
    for item in global_merged:
        low = item.title.lower()
        matched_sectors, notes = [], []
        for kws, sec, note in KEYWORD_SECTOR_MAP:
            if any(k in low for k in kws):
                matched_sectors.append(sec)
                notes.append(note)
        if not matched_sectors:
            matched_sectors, notes = ["Banking", "IT"], ["Broad FII / Nifty sentiment cue"]
        affected_stocks: List[str] = []
        for sec in matched_sectors[:2]:
            affected_stocks.extend(SECTOR_STOCKS.get(sec, [])[:4])
            sector_scores.setdefault(sec, []).append(item.score * 15.0)
        impacts.append(
            GlobalNewsImpact(
                title=item.title,
                source=item.source,
                published=item.published,
                link=item.link,
                sentiment=item.sentiment,
                affected_sectors=matched_sectors[:3],
                affected_stocks=list(dict.fromkeys(affected_stocks))[:8],
                impact_note=" | ".join(notes[:2]),
            )
        )

    sector_bias: Dict[str, Sentiment] = {
        sec: sentiment_from_score(sum(vals) / len(vals) if vals else 0.0, pos_thresh=8.0, neg_thresh=-8.0)
        for sec, vals in sector_scores.items()
    }
    nasdaq = next((q for q in global_quotes if q.ticker == "^IXIC"), None)
    if nasdaq and nasdaq.change_pct is not None:
        if nasdaq.change_pct >= 0.7:
            sector_bias["IT"] = "Positive"
        elif nasdaq.change_pct <= -0.7:
            sector_bias["IT"] = "Negative"

    avg_mkt = sum(market_scores) / max(len(market_scores), 1)
    avg_news = (sum(n.score for n in global_merged) / max(len(global_merged), 1)) * 12.0 if global_merged else 0.0
    g_score = round(max(-100.0, min(100.0, avg_mkt * 2.5 + avg_news)), 1)
    g_sent = sentiment_from_score(g_score, pos_thresh=10.0, neg_thresh=-10.0)

    # Commodities (Gold & Crude Oil)
    details: List[CommodityDetail] = []
    india_scores, gold_scores, crude_scores = [], [], []
    for ticker, meta in COMMODITY_TICKERS.items():
        snap = market_data.get_ticker_snapshot(market_data.commodity_dfs.get(ticker))
        cat = meta["category"]
        flow_label, _, mom_score = _detect_flow(snap["change_pct"], snap["five_day_change_pct"], snap["volume_ratio"])
        rel_news = gold_news if cat == "gold" else crude_news
        news_avg = (sum(n.score for n in rel_news) / max(len(rel_news), 1)) * 8.0 if rel_news else 0.0
        c_score = mom_score + news_avg
        c_sent = sentiment_from_score(c_score, pos_thresh=12.0, neg_thresh=-12.0)

        if cat == "crude":
            crude_scores.append(c_score)
            i_score = -c_score * 0.9
            i_sent = sentiment_from_score(i_score, pos_thresh=12.0, neg_thresh=-12.0)
            rationale = (
                "Rising crude pressures India inflation & margins (Paints/Aviation/Auto); tailwind for ONGC."
                if c_sent == "Positive"
                else (
                    "Crude sell-off cools inflation & boosts margins for Paints, Auto, Aviation & Nifty."
                    if c_sent == "Negative"
                    else "Stable crude keeps domestic inflation and input costs balanced."
                )
            )
            affected = SECTOR_STOCKS["Oil & Gas"] + SECTOR_STOCKS["Crude Sensitive"]
        else:
            gold_scores.append(c_score)
            if c_score >= 30:
                i_score, i_sent = -18.0, "Negative"
                rationale = "Sharp Gold safe-haven buying signals global risk-off caution (watch Titan/Muthoot)."
            elif c_score <= -25:
                i_score, i_sent = 12.0, "Positive"
                rationale = "Gold sell-off points to global risk-on rotation toward equities."
            else:
                i_score, i_sent = 0.0, "Neutral"
                rationale = "Orderly Gold action with neutral risk appetite."
            affected = SECTOR_STOCKS["Gold Sensitive"]

        india_scores.append(i_score)
        details.append(
            CommodityDetail(
                ticker=ticker,
                name=meta["name"],
                category=cat,  # type: ignore[arg-type]
                unit=meta["unit"],
                price=snap["price"],
                change_pct=snap["change_pct"],
                five_day_change_pct=snap["five_day_change_pct"],
                rsi_14=snap["rsi_14"],
                volume_ratio=snap["volume_ratio"],
                flow_signal=flow_label,
                commodity_sentiment=c_sent,
                india_equity_impact=i_sent,
                impact_rationale=rationale,
                affected_stocks=affected[:6],
                news=rel_news[:4] if ticker in ("GC=F", "BZ=F") else [],
            )
        )

    gold_sent = sentiment_from_score(sum(gold_scores) / max(len(gold_scores), 1), pos_thresh=12.0, neg_thresh=-12.0)
    crude_sent = sentiment_from_score(sum(crude_scores) / max(len(crude_scores), 1), pos_thresh=12.0, neg_thresh=-12.0)
    comm_score = round(max(-100.0, min(100.0, sum(india_scores) / max(len(india_scores), 1))), 1)
    comm_sent = sentiment_from_score(comm_score, pos_thresh=10.0, neg_thresh=-10.0)

    sp = next((q for q in global_quotes if q.ticker == "^GSPC"), None)
    brent = next((c for c in details if c.ticker == "BZ=F"), None)
    sp_txt = f"S&P 500 {sp.change_pct:+.2f}%" if sp and sp.change_pct is not None else "US mixed"
    brent_txt = f"Brent ${brent.price:.2f} ({brent.change_pct:+.2f}%)" if brent and brent.price and brent.change_pct is not None else "Brent N/A"

    await emit("agent_2", "completed", 100, f"Global {g_sent} ({sp_txt}) · Commodities→India {comm_sent}")
    return Agent2MacroOutput(
        global_sentiment=g_sent,
        global_score=g_score,
        global_summary=f"Global cues: {g_sent} ({sp_txt}, score {g_score:+.1f}).",
        global_markets=global_quotes,
        news_impacts=impacts[:14],
        sector_bias=sector_bias,
        commodities_sentiment=comm_sent,
        commodities_score=comm_score,
        gold_sentiment=gold_sent,
        crude_sentiment=crude_sent,
        commodities_summary=f"Gold {gold_sent} · {brent_txt} [{crude_sent}] → India impact {comm_sent}.",
        commodities=details,
    )
