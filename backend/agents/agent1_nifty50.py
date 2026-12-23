"""Agent 1: Scans all 50 Nifty constituents for bulk orders, major changes & quarterly results."""

import asyncio
from typing import Awaitable, Callable, Dict, List
from backend.config import NIFTY50_STOCKS
from backend.models import Agent1Nifty50Output, NewsItem, PillarAssessment, StockAnalysis
from backend.services.market_data import MarketDataStore
from backend.services.news_scraper import NewsScraper, _dedupe_news
from backend.services.sentiment_nlp import (
    BULK_ORDER_KEYWORDS,
    MAJOR_CHANGE_KEYWORDS,
    QUARTERLY_RESULT_KEYWORDS,
    score_text,
    sentiment_from_score,
)

ProgressFn = Callable[[str, str, int, str], Awaitable[None]]


def _evaluate_pillars(
    headlines: List[NewsItem],
    change_pct: float | None,
    five_day_pct: float | None,
    rsi_14: float | None,
) -> tuple[PillarAssessment, PillarAssessment, PillarAssessment, float]:
    order_hits = [h for h in headlines if any(k in h.title.lower() for k in BULK_ORDER_KEYWORDS)]
    change_hits = [h for h in headlines if any(k in h.title.lower() for k in MAJOR_CHANGE_KEYWORDS)]
    result_hits = [h for h in headlines if any(k in h.title.lower() for k in QUARTERLY_RESULT_KEYWORDS)]

    def _build(hits: List[NewsItem], empty_msg: str, ptype: str) -> tuple[PillarAssessment, float]:
        if not hits:
            if ptype == "results" and five_day_pct is not None:
                if five_day_pct >= 3.5 and (rsi_14 or 50) >= 58:
                    return PillarAssessment(status="Positive", summary="Pre-earnings accumulation (strong 5D momentum)"), 12.0
                if five_day_pct <= -3.5 and (rsi_14 or 50) <= 42:
                    return PillarAssessment(status="Negative", summary="Pre-earnings caution (weak 5D momentum)"), -12.0
            return PillarAssessment(status="Neutral", summary=empty_msg), 0.0

        avg = sum(h.score for h in hits) / len(hits)
        scaled = max(-100.0, min(100.0, avg * 24.0))
        status = sentiment_from_score(scaled, pos_thresh=14.0, neg_thresh=-14.0)
        if ptype == "order" and status == "Neutral" and any(
            w in hits[0].title.lower() for w in ("bags", "wins", "secures", "l1", "order", "contract")
        ):
            status, scaled = "Positive", max(scaled, 22.0)
        lbl = {"order": "Bulk/order flow", "change": "Corporate/regulatory news", "results": "Quarterly earnings cue"}[ptype]
        return PillarAssessment(status=status, summary=f"{lbl} leans {status.lower()} ({len(hits)} signal{'s' if len(hits)>1 else ''})", highlights=[h.title for h in hits[:3]]), scaled

    bulk_p, s_ord = _build(order_hits, "No fresh bulk order / deal wins", "order")
    chg_p, s_chg = _build(change_hits, "No major management, M&A, or regulatory shock", "change")
    res_p, s_res = _build(result_hits, "No fresh quarterly earnings surprise cue", "results")

    news_tone = (sum(h.score for h in headlines[:6]) / max(len(headlines[:6]), 1)) * 18.0 if headlines else 0.0
    price_score = 0.0
    if change_pct is not None:
        price_score += max(-20.0, min(20.0, change_pct * 7.5))
    if five_day_pct is not None:
        price_score += max(-15.0, min(15.0, five_day_pct * 2.5))
    if rsi_14 is not None:
        price_score += 8.0 if rsi_14 >= 60 else (-8.0 if rsi_14 <= 40 else 0.0)

    composite = 0.26 * s_ord + 0.24 * s_chg + 0.25 * s_res + 0.12 * news_tone + 0.13 * price_score
    return bulk_p, chg_p, res_p, round(max(-100.0, min(100.0, composite)), 1)


async def run_agent1_nifty50(
    market_data: MarketDataStore,
    scraper: NewsScraper,
    nse_announcements: Dict[str, List[Dict[str, str]]],
    emit: ProgressFn,
) -> Agent1Nifty50Output:
    total = len(NIFTY50_STOCKS)
    await emit("agent_1", "running", 3, f"Scanning all {total} Nifty 50 stocks...")
    completed = 0
    sem = asyncio.Semaphore(10)

    async def analyze_one(meta: Dict[str, str]) -> StockAnalysis:
        nonlocal completed
        sym, name, sector = meta["symbol"], meta["name"], meta["sector"]
        async with sem:
            g_news = await scraper.fetch_google_news(f'"{name}" OR "{sym}" stock order OR results OR quarter OR NSE', when="7d", limit=6)

        broad = scraper.match_broad_news_for_company(sym, name)
        filings: List[NewsItem] = []
        for ann in nse_announcements.get(sym, [])[:3]:
            sc, sent, tags = score_text(ann["title"])
            filings.append(NewsItem(title=ann["title"], source="NSE Filing", published=ann.get("date", ""), link=ann.get("link", ""), sentiment=sent, score=sc, tags=tags))

        all_news = _dedupe_news(filings + broad + g_news, limit=8)
        m = market_data.get_stock_metrics(sym)
        bulk_p, chg_p, res_p, composite = _evaluate_pillars(all_news, m["change_pct"], m["five_day_change_pct"], m["rsi_14"])
        sentiment = sentiment_from_score(composite, pos_thresh=10.0, neg_thresh=-10.0)

        completed += 1
        if completed % 5 == 0 or completed == total:
            await emit("agent_1", "running", min(98, int((completed / total) * 94) + 3), f"Scanned {completed}/{total} Nifty 50 stocks ({sym})")

        return StockAnalysis(
            symbol=sym, name=name, sector=sector, last_price=m["last_price"], change_pct=m["change_pct"],
            five_day_change_pct=m["five_day_change_pct"], volume_ratio=m["volume_ratio"], rsi_14=m["rsi_14"],
            sentiment=sentiment, score=composite, bulk_order=bulk_p, major_changes=chg_p, quarterly_results=res_p,
            headlines=all_news[:5],
        )

    stocks = await asyncio.gather(*(analyze_one(s) for s in NIFTY50_STOCKS))
    stocks.sort(key=lambda x: abs(x.score), reverse=True)

    pos_c = sum(1 for r in stocks if r.sentiment == "Positive")
    neg_c = sum(1 for r in stocks if r.sentiment == "Negative")
    neu_c = sum(1 for r in stocks if r.sentiment == "Neutral")
    avg_sc = sum(r.score for r in stocks) / max(len(stocks), 1)
    breadth = ((pos_c - neg_c) / max(len(stocks), 1)) * 100.0
    overall_score = round(0.55 * avg_sc + 0.45 * breadth, 1)
    overall = sentiment_from_score(overall_score, pos_thresh=8.0, neg_thresh=-8.0)

    leaders = [r.symbol for r in sorted(stocks, key=lambda x: x.score, reverse=True)[:4] if r.score > 0]
    summary = f"Nifty 50 breadth is {overall}: {pos_c} Positive, {neg_c} Negative, {neu_c} Neutral. Leaders: {', '.join(leaders) or 'Balanced'}."

    await emit("agent_1", "completed", 100, f"50/50 Nifty stocks scanned — {overall} ({pos_c}↑ / {neg_c}↓)")
    return Agent1Nifty50Output(
        sentiment=overall, score=overall_score, positive_count=pos_c, negative_count=neg_c,
        neutral_count=neu_c, summary=summary, stocks=stocks,
    )
