"""SQLite persistence & live outcome verification strictly for NIFTY 50 Naked Option Calls."""

import asyncio
import datetime as dt
import logging
import os
import sqlite3
import uuid
from pathlib import Path
from typing import List, Optional, Tuple
import pandas as pd
import yfinance as yf

from backend.models import (
    DecisionEvidence,
    NiftyOptionCall,
    TrackedCallRecord,
    TrackRecordSummary,
    TrackStatus,
)

logger = logging.getLogger(__name__)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

DATA_DIR = Path(os.environ.get("RA_MARKET_DATA_DIR", Path(__file__).resolve().parent.parent.parent / "data"))
DB_PATH = DATA_DIR / "nifty_options.db"


def _now_ist() -> dt.datetime:
    return dt.datetime.now(IST)


def _get_conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS nifty_calls (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            trade_date TEXT NOT NULL,
            created_at_ist TEXT NOT NULL,
            symbol TEXT NOT NULL,
            action TEXT NOT NULL,
            direction TEXT NOT NULL,
            entry_price REAL NOT NULL,
            stop_loss REAL NOT NULL,
            target_1 REAL NOT NULL,
            target_2 REAL NOT NULL,
            spot_entry REAL,
            spot_sl REAL,
            spot_t1 REAL,
            spot_t2 REAL,
            expiry TEXT,
            confidence REAL NOT NULL,
            status TEXT NOT NULL,
            last_checked_ist TEXT NOT NULL,
            current_price REAL,
            highest_since_call REAL,
            lowest_since_call REAL,
            pnl_pct REAL,
            outcome_note TEXT,
            details_json TEXT
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_nifty_date_sym ON nifty_calls (trade_date, symbol)")
    conn.commit()
    return conn


def _parse_expiry_date(expiry_str: Optional[str]) -> Optional[dt.date]:
    if not expiry_str:
        return None
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%d %b %Y"):
        try:
            return dt.datetime.strptime(expiry_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


def record_nifty_call(run_id: str, call: NiftyOptionCall) -> None:
    """Persist today's NIFTY 50 option call (deduplicated per trade_date + symbol)."""
    now = _now_ist()
    trade_date = now.strftime("%Y-%m-%d")
    ts_str = now.strftime("%d %b %Y, %I:%M %p IST")
    sym = f"NIFTY {call.strike_price} {call.option_type}"
    direction = "BULLISH" if call.option_type == "CE" else "BEARISH"
    details_json = call.decision_details.model_dump_json()

    conn = _get_conn()
    try:
        existing = conn.execute(
            "SELECT id, status FROM nifty_calls WHERE trade_date=? AND symbol=?",
            (trade_date, sym),
        ).fetchone()
        if existing:
            if existing["status"] == "OPEN":
                conn.execute(
                    """
                    UPDATE nifty_calls SET run_id=?, action=?, entry_price=?, stop_loss=?, target_1=?, target_2=?,
                    spot_entry=?, spot_sl=?, spot_t1=?, spot_t2=?, confidence=?, last_checked_ist=?, details_json=?
                    WHERE id=?
                    """,
                    (
                        run_id,
                        call.action,
                        call.entry_price,
                        call.stop_loss,
                        call.target_1,
                        call.target_2,
                        call.spot_price,
                        call.spot_stop_loss,
                        call.spot_target_1,
                        call.spot_target_2,
                        call.confidence,
                        ts_str,
                        details_json,
                        existing["id"],
                    ),
                )
            call.id = existing["id"]
        else:
            call_id = f"n50_{uuid.uuid4().hex[:8]}"
            call.id = call_id
            conn.execute(
                """
                INSERT INTO nifty_calls (
                    id, run_id, trade_date, created_at_ist, symbol, action, direction,
                    entry_price, stop_loss, target_1, target_2, spot_entry, spot_sl, spot_t1, spot_t2,
                    expiry, confidence, status, last_checked_ist, current_price, highest_since_call,
                    lowest_since_call, pnl_pct, outcome_note, details_json
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    call_id,
                    run_id,
                    trade_date,
                    ts_str,
                    sym,
                    call.action,
                    direction,
                    call.entry_price,
                    call.stop_loss,
                    call.target_1,
                    call.target_2,
                    call.spot_price,
                    call.spot_stop_loss,
                    call.spot_target_1,
                    call.spot_target_2,
                    call.expiry,
                    call.confidence,
                    "OPEN",
                    ts_str,
                    call.spot_price,
                    call.spot_price,
                    call.spot_price,
                    0.0,
                    "Active — awaiting market trigger & live verification",
                    details_json,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def _evaluate_nifty_bars(
    row: sqlite3.Row,
    df: pd.DataFrame,
    today_ist: dt.date,
) -> Tuple[TrackStatus, float, float, float, float, str]:
    is_bull = row["direction"] == "BULLISH"
    entry = float(row["spot_entry"] or row["entry_price"])
    sl = float(row["spot_sl"] or row["stop_loss"])
    t1 = float(row["spot_t1"] or row["target_1"])
    t2 = float(row["spot_t2"] or row["target_2"])
    call_date = dt.datetime.strptime(row["trade_date"], "%Y-%m-%d").date()

    after_hours = False
    try:
        created_dt = dt.datetime.strptime(row["created_at_ist"].replace(" IST", ""), "%d %b %Y, %I:%M %p")
        if created_dt.hour > 15 or (created_dt.hour == 15 and created_dt.minute >= 30):
            after_hours = True
    except Exception:
        pass

    idx_dates = pd.to_datetime(df.index).date
    sub = df.loc[idx_dates > call_date] if after_hours else df.loc[idx_dates >= call_date]
    if sub.empty:
        latest = round(float(df["Close"].iloc[-1]), 2)
        return row["status"], latest, latest, latest, 0.0, "Active — awaiting next trading session"

    latest_close = round(float(sub["Close"].iloc[-1]), 2)
    highest = round(float(sub["High"].max()), 2)
    lowest = round(float(sub["Low"].min()), 2)

    spot_delta = (latest_close - entry) * (1 if is_bull else -1)
    est_opt_pnl = ((spot_delta * 0.52) / max(float(row["entry_price"]), 1.0)) * 100.0
    pnl_pct = round(max(-100.0, min(350.0, est_opt_pnl)), 1)

    status: TrackStatus = row["status"]
    note = row["outcome_note"] or "Monitoring"
    t1_hit_date: Optional[str] = None

    for bar_dt, bar in sub.iterrows():
        b_str = bar_dt.strftime("%d %b") if hasattr(bar_dt, "strftime") else str(bar_dt)[:10]
        b_high, b_low = float(bar["High"]), float(bar["Low"])
        if is_bull:
            if b_low <= sl and t1_hit_date is None and status == "OPEN":
                sl_pct = round(((float(row["stop_loss"]) - float(row["entry_price"])) / max(float(row["entry_price"]), 1.0)) * 100.0, 1)
                return "STOP_LOSS_HIT", latest_close, highest, lowest, sl_pct, f"Spot SL breached on {b_str} (Low {b_low:,.1f})"
            if t2 > 0 and b_high >= t2:
                t2_pct = round(((float(row["target_2"]) - float(row["entry_price"])) / max(float(row["entry_price"]), 1.0)) * 100.0, 1)
                return "TARGET_2_HIT", latest_close, highest, lowest, t2_pct, f"Target 2 achieved on {b_str} (High {b_high:,.1f})"
            if t1 > 0 and b_high >= t1:
                t1_hit_date = b_str
                t1_pct = round(((float(row["target_1"]) - float(row["entry_price"])) / max(float(row["entry_price"]), 1.0)) * 100.0, 1)
                status = "TARGET_1_HIT"
                pnl_pct = max(pnl_pct, t1_pct)
                note = f"Target 1 achieved on {b_str} (High {b_high:,.1f})"
        else:
            if b_high >= sl and t1_hit_date is None and status == "OPEN":
                sl_pct = round(((float(row["stop_loss"]) - float(row["entry_price"])) / max(float(row["entry_price"]), 1.0)) * 100.0, 1)
                return "STOP_LOSS_HIT", latest_close, highest, lowest, sl_pct, f"Spot SL breached on {b_str} (High {b_high:,.1f})"
            if t2 > 0 and b_low <= t2:
                t2_pct = round(((float(row["target_2"]) - float(row["entry_price"])) / max(float(row["entry_price"]), 1.0)) * 100.0, 1)
                return "TARGET_2_HIT", latest_close, highest, lowest, t2_pct, f"Target 2 achieved on {b_str} (Low {b_low:,.1f})"
            if t1 > 0 and b_low <= t1:
                t1_hit_date = b_str
                t1_pct = round(((float(row["target_1"]) - float(row["entry_price"])) / max(float(row["entry_price"]), 1.0)) * 100.0, 1)
                status = "TARGET_1_HIT"
                pnl_pct = max(pnl_pct, t1_pct)
                note = f"Target 1 achieved on {b_str} (Low {b_low:,.1f})"

    exp_d = _parse_expiry_date(row["expiry"])
    if exp_d and today_ist > exp_d and status == "OPEN":
        status = "EXPIRED_PROFIT" if pnl_pct > 0 else "EXPIRED_LOSS"
        note = f"Option expired on {row['expiry']} ({pnl_pct:+.1f}% est.)"

    if status == "OPEN":
        note = f"Live Spot ₹{latest_close:,.1f} ({pnl_pct:+.1f}% est. opt) · Range {lowest:,.0f}–{highest:,.0f}"

    return status, latest_close, highest, lowest, pnl_pct, note


async def verify_nifty_calls(nifty_df: Optional[pd.DataFrame] = None) -> Tuple[int, List[str]]:
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM nifty_calls WHERE status IN ('OPEN', 'TARGET_1_HIT') ORDER BY trade_date DESC"
        ).fetchall()
        if not rows:
            return 0, []

        df = nifty_df
        if df is None or df.empty:
            def _fetch() -> Optional[pd.DataFrame]:
                try:
                    raw = yf.download("^NSEI", period="2mo", interval="1d", auto_adjust=False, progress=False)
                    if raw is not None and not raw.empty:
                        if isinstance(raw.columns, pd.MultiIndex):
                            raw.columns = raw.columns.get_level_values(0)
                        return raw.dropna(subset=["Close"])
                except Exception as exc:
                    logger.warning("NIFTY tracker fetch failed: %s", exc)
                return None

            df = await asyncio.to_thread(_fetch)

        if df is None or df.empty:
            return 0, []

        now = _now_ist()
        today_ist = now.date()
        ts_str = now.strftime("%d %b %Y, %I:%M %p IST")
        newly_resolved = 0
        notes: List[str] = []

        for r in rows:
            prev_status = r["status"]
            new_status, cur_p, hi, lo, pnl, note = _evaluate_nifty_bars(r, df, today_ist)
            conn.execute(
                """
                UPDATE nifty_calls SET status=?, last_checked_ist=?, current_price=?,
                highest_since_call=?, lowest_since_call=?, pnl_pct=?, outcome_note=?
                WHERE id=?
                """,
                (new_status, ts_str, cur_p, hi, lo, pnl, note, r["id"]),
            )
            if new_status != prev_status:
                newly_resolved += 1
                notes.append(f"{r['symbol']} ({r['trade_date']}) → {new_status.replace('_', ' ')}: {note}")

        conn.commit()
        return newly_resolved, notes
    finally:
        conn.close()


def get_track_record(
    newly_resolved_count: int = 0,
    newly_resolved_notes: Optional[List[str]] = None,
    limit: int = 100,
) -> TrackRecordSummary:
    conn = _get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM nifty_calls ORDER BY trade_date DESC, created_at_ist DESC LIMIT ?",
            (limit,),
        ).fetchall()
    finally:
        conn.close()

    records: List[TrackedCallRecord] = []
    for r in rows:
        details = None
        if r["details_json"]:
            try:
                details = DecisionEvidence.model_validate_json(r["details_json"])
            except Exception:
                details = None
        records.append(
            TrackedCallRecord(
                id=r["id"],
                run_id=r["run_id"],
                trade_date=r["trade_date"],
                created_at_ist=r["created_at_ist"],
                symbol=r["symbol"],
                action=r["action"],
                direction=r["direction"],
                entry_price=r["entry_price"],
                stop_loss=r["stop_loss"],
                target_1=r["target_1"],
                target_2=r["target_2"],
                spot_entry=r["spot_entry"],
                spot_sl=r["spot_sl"],
                spot_t1=r["spot_t1"],
                spot_t2=r["spot_t2"],
                expiry=r["expiry"],
                confidence=r["confidence"],
                status=r["status"],
                last_checked_ist=r["last_checked_ist"],
                current_price=r["current_price"],
                highest_since_call=r["highest_since_call"],
                lowest_since_call=r["lowest_since_call"],
                pnl_pct=r["pnl_pct"],
                outcome_note=r["outcome_note"] or "",
                decision_details=details,
            )
        )

    win_statuses = {"TARGET_1_HIT", "TARGET_2_HIT", "EXPIRED_PROFIT"}
    loss_statuses = {"STOP_LOSS_HIT", "EXPIRED_LOSS"}
    t1_hits = sum(1 for x in records if x.status == "TARGET_1_HIT")
    t2_hits = sum(1 for x in records if x.status == "TARGET_2_HIT")
    sl_hits = sum(1 for x in records if x.status == "STOP_LOSS_HIT")
    wins = sum(1 for x in records if x.status in win_statuses)
    losses = sum(1 for x in records if x.status in loss_statuses)
    open_c = sum(1 for x in records if x.status == "OPEN")
    evaluated = wins + losses
    win_rate = round((wins / evaluated) * 100.0, 1) if evaluated > 0 else None
    pnls = [x.pnl_pct for x in records if x.pnl_pct is not None]
    avg_pnl = round(sum(pnls) / len(pnls), 1) if pnls else None

    return TrackRecordSummary(
        last_verified_ist=_now_ist().strftime("%d %b %Y, %I:%M:%S %p IST"),
        total_calls=len(records),
        evaluated_calls=evaluated,
        open_calls=open_c,
        target_1_hits=t1_hits,
        target_2_hits=t2_hits,
        stop_loss_hits=sl_hits,
        wins=wins,
        losses=losses,
        win_rate_pct=win_rate,
        avg_pnl_pct=avg_pnl,
        newly_resolved_count=newly_resolved_count,
        newly_resolved_notes=newly_resolved_notes or [],
        records=records,
    )
