"""Orchestrates the 5 focused NIFTY 50 agents + SQLite outcome verifier with live SSE streaming."""

import asyncio
import datetime as dt
import json
import logging
import os
import time
import uuid
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, Optional

from backend.agents.agent1_nifty50 import run_agent1_nifty50
from backend.agents.agent2_macro_commodities import run_agent2_macro_commodities
from backend.agents.agent5_nifty_option import run_agent5_nifty_option
from backend.agents.agent5_technicals import _analyze_index
from backend.agents.agent6_price_action import _analyze_pa
from backend.models import FullAnalysisReport
from backend.services.market_data import MarketDataStore
from backend.services.news_scraper import NewsScraper
from backend.services.nse_client import NSEClient
from backend.services.tracker_db import (
    get_track_record,
    record_nifty_call,
    verify_nifty_calls,
)

logger = logging.getLogger(__name__)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DATA_DIR = Path(os.environ.get("RA_MARKET_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
LATEST_REPORT_PATH = DATA_DIR / "latest_nifty_report.json"


def now_ist() -> dt.datetime:
    return dt.datetime.now(IST)


def get_market_session(t: Optional[dt.datetime] = None) -> str:
    cur = t or now_ist()
    if cur.weekday() >= 5:
        return "Weekend / Market Closed"
    mins = cur.hour * 60 + cur.minute
    if 8 * 60 <= mins < 9 * 60:
        return "Morning Prep Window (8:00–9:00 AM IST)"
    if 9 * 60 <= mins < 9 * 60 + 15:
        return "NSE Pre-Open Session (9:00–9:15 AM IST)"
    if 9 * 60 + 15 <= mins <= 15 * 60 + 30:
        return "NSE Live Market (9:15 AM–3:30 PM IST)"
    return "After-Market / Overnight Prep"


def load_latest_report() -> Optional[Dict[str, Any]]:
    if LATEST_REPORT_PATH.exists():
        try:
            data = json.loads(LATEST_REPORT_PATH.read_text(encoding="utf-8"))
            if "agent5_option_call" in data:
                data["track_record"] = get_track_record().model_dump()
                return data
            return None
        except Exception:
            return None
    return None


def save_latest_report(report: FullAnalysisReport) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LATEST_REPORT_PATH.write_text(report.model_dump_json(indent=2), encoding="utf-8")


async def run_full_analysis_stream() -> AsyncGenerator[Dict[str, Any], None]:
    queue: asyncio.Queue[Optional[Dict[str, Any]]] = asyncio.Queue()
    run_id = uuid.uuid4().hex[:10]
    t0 = time.perf_counter()

    async def emit_event(event_type: str, payload: Dict[str, Any]) -> None:
        await queue.put({"event": event_type, "data": {**payload, "timestamp_ist": now_ist().strftime("%H:%M:%S IST")}})

    async def emit_agent(agent_id: str, status: str, progress: int, message: str) -> None:
        await emit_event("agent_progress", {"agent_id": agent_id, "status": status, "progress": progress, "message": message})

    async def pipeline() -> None:
        try:
            await emit_event("phase", {"phase": "preload", "message": "Fetching live NIFTY 50 OHLCV, RSS feeds & verifying past calls..."})
            market_data = MarketDataStore()
            async with NewsScraper(concurrency=10) as scraper, NSEClient() as nse_client:
                _, _, nse_announcements = await asyncio.gather(
                    market_data.preload_all(),
                    scraper.preload_indian_market_feeds(),
                    nse_client.fetch_corporate_announcements(),
                )

                newly_resolved, resolved_notes = await verify_nifty_calls(market_data.nifty_daily)

                await emit_event("phase", {"phase": "wave_1", "message": "Running Agents 1–4 in parallel (Nifty 50, Global/Commodities, Charts & Price Action)..."})

                async def run_a3():
                    await emit_agent("agent_3", "running", 30, "Computing EMA, RSI, MACD, Supertrend, ADX & BB on NIFTY 50...")
                    res = _analyze_index("NIFTY 50", "^NSEI", market_data.nifty_daily, market_data.nifty_intraday)
                    await emit_agent("agent_3", "completed", 100, f"NIFTY 50 Technicals: {res.sentiment} ({res.score:+.1f})")
                    return res

                async def run_a4():
                    await emit_agent("agent_4", "running", 30, "Mapping NIFTY 50 swing structure, CPR pivots & candles...")
                    res = _analyze_pa("NIFTY 50", market_data.nifty_daily)
                    await emit_agent("agent_4", "completed", 100, f"NIFTY 50 Price Action: {res.sentiment} ({res.market_structure})")
                    return res

                a1, a2, a3, a4 = await asyncio.gather(
                    run_agent1_nifty50(market_data, scraper, nse_announcements, emit_agent),
                    run_agent2_macro_commodities(market_data, scraper, emit_agent),
                    run_a3(),
                    run_a4(),
                )

                await emit_event("phase", {"phase": "wave_2", "message": "Agent 5 generating final NIFTY 50 Naked Option Call..."})
                a5 = await run_agent5_nifty_option(a1, a2, a3, a4, nse_client, emit_agent)

            if a5.trade_possible:
                record_nifty_call(run_id, a5)
            track_record = get_track_record(newly_resolved_count=newly_resolved, newly_resolved_notes=resolved_notes)

            duration = round(time.perf_counter() - t0, 2)
            ts = now_ist()
            report = FullAnalysisReport(
                run_id=run_id,
                generated_at_ist=ts.strftime("%d %b %Y, %I:%M:%S %p IST"),
                duration_seconds=duration,
                market_session=get_market_session(ts),
                agent1_nifty50=a1,
                agent2_macro=a2,
                agent3_technicals=a3,
                agent4_price_action=a4,
                agent5_option_call=a5,
                track_record=track_record,
            )
            save_latest_report(report)
            await emit_event("complete", {"report": report.model_dump()})
        except Exception as exc:
            logger.exception("Pipeline failed")
            await emit_event("error", {"message": f"Analysis pipeline error: {exc}"})
        finally:
            await queue.put(None)

    task = asyncio.create_task(pipeline())
    try:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield item
    finally:
        if not task.done():
            task.cancel()
