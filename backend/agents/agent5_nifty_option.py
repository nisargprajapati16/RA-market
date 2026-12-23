"""Agent 5: NIFTY 50 Naked Option Call Strategist (synthesizes Agents 1–4 + NSE Option Chain)."""

from typing import Awaitable, Callable, Dict, List, Literal
from backend.config import LOT_SIZES, STRIKE_STEPS
from backend.models import (
    Agent1Nifty50Output,
    Agent2MacroOutput,
    DecisionEvidence,
    FactorScore,
    IndexPriceActionReport,
    IndexTechnicalReport,
    NiftyOptionCall,
    OptionChainSnapshot,
    Sentiment,
)
from backend.services.nse_client import (
    NSEClient,
    black_scholes_price,
    next_expiry_date,
    round_to_strike,
)

ProgressFn = Callable[[str, str, int, str], Awaitable[None]]


def _score_to_0_100(s: float) -> float:
    return round(max(5.0, min(98.0, 50.0 + s * 0.5)), 1)


async def run_agent5_nifty_option(
    agent1: Agent1Nifty50Output,
    agent2: Agent2MacroOutput,
    tech: IndexTechnicalReport,
    pa: IndexPriceActionReport,
    nse_client: NSEClient,
    emit: ProgressFn,
) -> NiftyOptionCall:
    await emit("agent_5", "running", 25, "Fetching live NIFTY Spot & Option Chain from Groww (groww.in)...")
    chain_raw = await nse_client.fetch_option_chain("NIFTY")

    await emit("agent_5", "running", 65, "Synthesizing all 4 agents into final NIFTY 50 Naked Option Call...")
    vix_q = next((q for q in agent2.global_markets if q.ticker == "^INDIAVIX"), None)
    vix = float(vix_q.price) if vix_q and vix_q.price else 13.8

    # Prefer live Groww NIFTY Spot, Open, VWAP & Lot Size when available
    spot = float(chain_raw["underlying"]) if chain_raw and chain_raw.get("underlying") else tech.spot_price
    live_vwap = 0.0
    live_open = spot
    prev_close = pa.pivots.pdc or spot
    if chain_raw and chain_raw.get("spot_info"):
        si = chain_raw["spot_info"]
        tech.spot_price = spot
        tech.change_pct = float(si.get("change_pct") or tech.change_pct)
        live_vwap = float(si.get("vwap") or 0.0)
        live_open = float(si.get("open") or spot)
        if si.get("close"):
            prev_close = float(si["close"])
        pa.spot_price = spot
    atr = tech.atr_14
    pdh, pdl, pivot = pa.pivots.pdh, pa.pivots.pdl, pa.pivots.pivot
    step = STRIKE_STEPS["NIFTY"]
    lot = int(chain_raw["lot_size"]) if chain_raw and chain_raw.get("lot_size") else LOT_SIZES["NIFTY"]
    fallback_expiry, days_rem = next_expiry_date("NIFTY")

    # Filtered 15m ORB Exhaustion Guard: Opening Gap <= 0.80%
    gap_pct = abs((live_open - prev_close) / max(prev_close, 1.0)) * 100.0 if prev_close > 0 else 0.0
    gap_exhausted = gap_pct > 0.80

    oc_snap = OptionChainSnapshot(expiry=fallback_expiry)
    pcr_adj = 0.0
    if chain_raw:
        oc_snap = OptionChainSnapshot(
            source=chain_raw.get("source", "Live NSE Option Chain"),
            expiry=chain_raw.get("expiry", fallback_expiry),
            pcr=chain_raw.get("pcr"),
            max_pain=chain_raw.get("max_pain"),
            highest_call_oi_strike=chain_raw.get("highest_call_oi_strike"),
            highest_put_oi_strike=chain_raw.get("highest_put_oi_strike"),
            atm_iv=chain_raw.get("atm_iv"),
        )
        if oc_snap.pcr is not None:
            if 1.05 <= oc_snap.pcr <= 1.45:
                pcr_adj = 8.0
            elif 0.55 <= oc_snap.pcr <= 0.85:
                pcr_adj = -8.0

    # Weighted synthesis for NIFTY 50: Technicals 30% + Price Action 26% + Nifty50 Breadth 22% + Global 14% + Gold/Crude 8%
    composite = (
        0.30 * tech.score
        + 0.26 * pa.score
        + 0.22 * agent1.score
        + 0.14 * agent2.global_score
        + 0.08 * agent2.commodities_score
        + pcr_adj
    )
    final_score = round(max(-100.0, min(100.0, composite)), 1)
    is_bullish = final_score >= 0
    opt_type: Literal["CE", "PE"] = "CE" if is_bullish else "PE"

    # Filtered 15m ORB Trend & Pivot Alignment Gate
    pivot_aligned_ce = spot >= pivot and tech.intraday_15m_sentiment != "Negative"
    pivot_aligned_pe = spot <= pivot and tech.intraday_15m_sentiment != "Positive"

    if not gap_exhausted and final_score >= 12.0 and pivot_aligned_ce:
        action: Literal["BUY CALL (CE)", "BUY PUT (PE)", "ENJOY DAY OFF"] = "BUY CALL (CE)"
        trade_possible = True
    elif not gap_exhausted and final_score <= -12.0 and pivot_aligned_pe:
        action = "BUY PUT (PE)"
        trade_possible = True
    else:
        action = "ENJOY DAY OFF"
        trade_possible = False

    atm = round_to_strike(spot, "NIFTY") if spot > 0 else 25000
    strike = (atm - step if opt_type == "CE" else atm + step) if vix >= 17.5 else atm

    pricing_source = "Estimated (Black-Scholes + VIX)"
    entry_price = 0.0
    if chain_raw and strike in (chain_raw.get("strikes") or {}):
        row = chain_raw["strikes"][strike]
        ltp = row["ce_ltp"] if opt_type == "CE" else row["pe_ltp"]
        if ltp and ltp > 5:
            entry_price = round(float(ltp), 1)
            pricing_source = chain_raw.get("source", "Live Option Chain LTP")

    if entry_price <= 0:
        iv_used = oc_snap.atm_iv or max(vix * 0.98, 11.5)
        entry_price = black_scholes_price(spot or atm, strike, days_rem, iv_used, option_type=opt_type)

    # Filtered 15m ORB Proven Levels: -18% SL / +12% Target 1 (66.7% 1Y WR) / +30% Target 2 (Trend Runner)
    delta = 0.60 if strike != atm else 0.52
    stop_loss = round(max(5.0, entry_price * 0.82), 1)
    target_1 = round(entry_price * 1.12, 1)
    target_2 = round(entry_price * 1.30, 1)
    risk = max(entry_price - stop_loss, 5.0)

    spot_sl_pts = round((entry_price - stop_loss) / delta, 1)
    spot_t1_pts = round((target_1 - entry_price) / delta, 1)
    spot_t2_pts = round((target_2 - entry_price) / delta, 1)

    if opt_type == "CE":
        spot_sl = round(spot - spot_sl_pts, 1) if spot else 0.0
        spot_t1 = round(spot + spot_t1_pts, 1) if spot else 0.0
        spot_t2 = round(spot + spot_t2_pts, 1) if spot else 0.0
        spot_trigger = f"Filtered 15m ORB: Buy CE on 15m candle CLOSE (body ≥ 55%) above First 15m High (09:40–11:30 AM IST, above Pivot {pivot:,.1f})"
    else:
        spot_sl = round(spot + spot_sl_pts, 1) if spot else 0.0
        spot_t1 = round(spot - spot_t1_pts, 1) if spot else 0.0
        spot_t2 = round(spot - spot_t2_pts, 1) if spot else 0.0
        spot_trigger = f"Filtered 15m ORB: Buy PE on 15m candle CLOSE (body ≥ 55%) below First 15m Low (09:40–11:30 AM IST, below Pivot {pivot:,.1f})"

    rr_t1 = 0.7
    rr_t2 = 1.7

    votes: Dict[str, Sentiment] = {
        "Nifty 50 Stocks": agent1.sentiment,
        "Global Macro": agent2.global_sentiment,
        "Gold & Crude": agent2.commodities_sentiment,
        "Technical Indicators": tech.sentiment,
        "Price Action & CPR": pa.sentiment,
    }
    agree = sum(1 for v in votes.values() if v == ("Positive" if is_bullish else "Negative"))
    confidence = round(min(92.0, max(35.0, 30.0 + abs(final_score) * 0.65 + (agree / len(votes)) * 24.0)), 1)

    rationale = [
        f"Composite NIFTY 50 score: {final_score:+.1f}/100 ({agree}/{len(votes)} pillars aligned {'Bullish' if is_bullish else 'Bearish'}).",
        f"Technicals ({tech.sentiment}, {tech.score:+.1f}) + Price Action ({pa.sentiment}, {pa.market_structure}).",
        f"CPR Structure: {pa.pivots.cpr_type}. Pivot {pivot:,.1f} · PDH {pdh:,.1f} · PDL {pdl:,.1f}.",
    ]
    if oc_snap.pcr is not None:
        rationale.append(
            f"NSE Option Chain PCR {oc_snap.pcr:.2f} · Max Pain {oc_snap.max_pain} · Call Wall {oc_snap.highest_call_oi_strike} / Put Wall {oc_snap.highest_put_oi_strike}."
        )

    risk_warnings = [
        "Filtered 15m ORB Rule: Enter ONLY between 09:40–11:30 AM IST after a strong 15m candle close (body ≥ 55%).",
        f"Strict -18% SL at ₹{stop_loss:,.1f} (max risk ≈ ₹{int(risk * lot):,} per 1 lot of {lot} qty); Target 1 = +12% (₹{target_1:,.1f}).",
    ]
    if gap_exhausted:
        risk_warnings.insert(0, f"Opening Gap ({gap_pct:.2f}%) exceeds 0.80% exhaustion limit — skip today & Enjoy Day Off.")
    elif not trade_possible:
        risk_warnings.insert(0, "Signals are mixed or not aligned with Daily Pivot/15m EMA20 — Enjoy your day off!")
    if vix >= 18.0:
        risk_warnings.append(f"Elevated India VIX ({vix:.2f}): reduce lot size and prefer ITM strike.")

    factors = [
        FactorScore(
            name="NIFTY 50 Technical Indicators (EMA, RSI, MACD, Supertrend, ADX)",
            score=_score_to_0_100(tech.score if is_bullish else -tech.score),
            signal=tech.sentiment,
            detail=f"Score {tech.score:+.1f} · Trend {tech.trend_strength} · {tech.intraday_summary}",
        ),
        FactorScore(
            name="NIFTY 50 Pure Price Action (Structure, CPR & Candlesticks)",
            score=_score_to_0_100(pa.score if is_bullish else -pa.score),
            signal=pa.sentiment,
            detail=f"{pa.market_structure} · {pa.gap_context} · {', '.join(pa.candlestick_patterns[:2])}",
        ),
        FactorScore(
            name="Nifty 50 Constituents Breadth (Orders, Changes & Results)",
            score=_score_to_0_100(agent1.score if is_bullish else -agent1.score),
            signal=agent1.sentiment,
            detail=agent1.summary,
        ),
        FactorScore(
            name="Global Markets & Cross-Border Macro Cues",
            score=_score_to_0_100(agent2.global_score if is_bullish else -agent2.global_score),
            signal=agent2.global_sentiment,
            detail=agent2.global_summary,
        ),
        FactorScore(
            name="Gold & Crude Oil Impact on NIFTY 50",
            score=_score_to_0_100(agent2.commodities_score if is_bullish else -agent2.commodities_score),
            signal=agent2.commodities_sentiment,
            detail=agent2.commodities_summary,
        ),
    ]

    tech_snap = {
        "NIFTY 50 Spot": f"₹{spot:,.1f} ({tech.change_pct:+.2f}%)",
        "Strike & Expiry": f"{strike} {opt_type} · {oc_snap.expiry}",
        "Central Pivot / CPR": f"{pivot:,.1f} ({pa.pivots.bc:,.0f}–{pa.pivots.tc:,.0f})",
        "PDH / PDL": f"{pdh:,.1f} / {pdl:,.1f}",
        "Daily ATR (14)": f"{atr:.1f} pts ({tech.atr_pct}%)",
        "India VIX": f"{vix:.2f}",
        "Spot SL / T1 / T2": f"{spot_sl:,.0f} / {spot_t1:,.0f} / {spot_t2:,.0f}",
        "Pricing Source": pricing_source,
    }

    decision_details = DecisionEvidence(
        headline=f"NIFTY {strike} {opt_type} — {action}",
        summary=(
            f"Decision blends Technicals ({tech.sentiment}), Price Action ({pa.sentiment}), "
            f"Nifty 50 Breadth ({agent1.sentiment}), Global Macro ({agent2.global_sentiment}), and Commodities ({agent2.commodities_sentiment})."
        ),
        factors=factors,
        technical_snapshot=tech_snap,
        catalysts=rationale,
        invalidation_rule=f"Exit immediately if Option hits ₹{stop_loss:,.1f} OR NIFTY Spot breaches {spot_sl:,.1f}.",
        risk_notes=risk_warnings,
        news=[],
    )

    if vix < 12.5:
        regime = f"Low Volatility (India VIX {vix:.2f}) — Option premiums inexpensive; watch breakout expansion."
    elif vix <= 17.5:
        regime = f"Balanced Volatility (India VIX {vix:.2f}) — Favorable regime for ATM directional option buying."
    else:
        regime = f"High Volatility (India VIX {vix:.2f}) — Wide swings expected; use ITM strike & strict sizing."

    checklist = [
        "09:15–09:30 AM: Mark First 15-min Candle High (ORH) & Low (ORL); skip if range > 0.65% or Gap > 0.80%.",
        f"Trend Filter: Confirm NIFTY is {'above' if opt_type == 'CE' else 'below'} Daily Pivot ({pivot:,.1f}) & 15m EMA 20.",
        f"09:40–11:30 AM: Wait for 1 full 15m candle CLOSE (body ≥ 55%) {'above ORH' if opt_type == 'CE' else 'below ORL'}.",
        f"Execution: Buy NIFTY {strike} {opt_type} with hard -18% SL (₹{stop_loss:,.1f}) & +12% Target 1 (₹{target_1:,.1f}).",
        "No fresh entries after 11:30 AM IST; book at +12% (66.7% 1Y WR) or trail SL to cost for +30% T2.",
    ]

    await emit(
        "agent_5",
        "completed",
        100,
        f"NIFTY {strike} {opt_type} ({action}) ready" if trade_possible else "No clean edge today — Enjoy Day Off",
    )
    return NiftyOptionCall(
        trade_possible=trade_possible,
        action=action,
        option_type=opt_type,
        strike_price=strike,
        expiry=oc_snap.expiry,
        lot_size=lot,
        spot_price=spot,
        spot_trigger=spot_trigger,
        entry_price=entry_price,
        entry_zone=f"₹{round(entry_price * 0.96, 1):,.1f} – ₹{round(entry_price * 1.04, 1):,.1f}",
        stop_loss=stop_loss,
        spot_stop_loss=spot_sl,
        spot_target_1=spot_t1,
        spot_target_2=spot_t2,
        target_1=target_1,
        target_2=target_2,
        risk_reward=f"1:{rr_t1} (T1) / 1:{rr_t2} (T2)",
        confidence=confidence,
        pricing_source=pricing_source,
        market_regime=regime,
        india_vix=round(vix, 2),
        rationale=rationale,
        risk_warnings=risk_warnings,
        agent_votes=votes,
        option_chain=oc_snap,
        morning_checklist=checklist,
        decision_details=decision_details,
    )
