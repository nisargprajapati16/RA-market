"""Pure Price Action, Market Structure, CPR Pivots & Candlestick Pattern engine (used by Agent 3)."""

from typing import List, Tuple
import pandas as pd

from backend.models import (
    IndexPriceActionReport,
    PivotLevels,
)
from backend.services.sentiment_nlp import sentiment_from_score


def _detect_candlestick_patterns(df: pd.DataFrame) -> Tuple[List[str], float]:
    if len(df) < 4:
        return [], 0.0
    c = df.iloc[-1]
    p = df.iloc[-2]
    p2 = df.iloc[-3]

    o1, h1, l1, cl1 = float(c["Open"]), float(c["High"]), float(c["Low"]), float(c["Close"])
    o0, h0, l0, cl0 = float(p["Open"]), float(p["High"]), float(p["Low"]), float(p["Close"])
    o_2, cl_2 = float(p2["Open"]), float(p2["Close"])

    body1 = abs(cl1 - o1)
    rng1 = max(h1 - l1, 1e-6)
    upper_wick = h1 - max(o1, cl1)
    lower_wick = min(o1, cl1) - l1
    body0 = abs(cl0 - o0)

    patterns: List[str] = []
    score = 0.0

    # Bullish / Bearish Engulfing
    if cl0 < o0 and cl1 > o1 and cl1 >= o0 and o1 <= cl0 and body1 > body0 * 1.05:
        patterns.append("Bullish Engulfing (Reversal/Continuation)")
        score += 24
    elif cl0 > o0 and cl1 < o1 and cl1 <= o0 and o1 >= cl0 and body1 > body0 * 1.05:
        patterns.append("Bearish Engulfing (Supply Rejection)")
        score -= 24

    # Hammer / Pin Bar Rejection
    if lower_wick >= body1 * 2.0 and upper_wick <= body1 * 0.6 and body1 / rng1 <= 0.35:
        patterns.append("Bullish Hammer / Lower-Wick Rejection")
        score += 18
    elif upper_wick >= body1 * 2.0 and lower_wick <= body1 * 0.6 and body1 / rng1 <= 0.35:
        patterns.append("Shooting Star / Upper-Wick Rejection")
        score -= 18

    # Marubozu (Strong conviction candle)
    if body1 / rng1 >= 0.72:
        if cl1 > o1:
            patterns.append("Bullish Marubozu (Strong Buyer Control)")
            score += 20
        else:
            patterns.append("Bearish Marubozu (Strong Seller Control)")
            score -= 20

    # Inside Bar (Coiling for breakout!)
    if h1 <= h0 and l1 >= l0:
        patterns.append("Inside Bar Coil (Watch PDH/PDL Breakout)")

    # Outside Bar
    if h1 > h0 and l1 < l0:
        if cl1 > o1:
            patterns.append("Bullish Outside Expansion Bar")
            score += 14
        else:
            patterns.append("Bearish Outside Expansion Bar")
            score -= 14

    # Doji / Indecision
    if body1 / rng1 <= 0.12:
        patterns.append("Doji Indecision Candle (Wait for Open Direction)")

    # 3-day momentum streak
    if cl1 > o1 and cl0 > o0 and cl_2 > o_2:
        patterns.append("3-Day Bullish Momentum Sequence")
        score += 10
    elif cl1 < o1 and cl0 < o0 and cl_2 < o_2:
        patterns.append("3-Day Bearish Selling Sequence")
        score -= 10

    if not patterns:
        if cl1 > o1:
            patterns.append("Healthy Green Closing Candle")
            score += 6
        else:
            patterns.append("Red Closing Candle")
            score -= 6

    return patterns, score


def _detect_swings_and_sr(df: pd.DataFrame) -> Tuple[str, float, List[float], List[float]]:
    window = df.tail(35).reset_index(drop=True)
    highs = window["High"].to_numpy(dtype=float)
    lows = window["Low"].to_numpy(dtype=float)
    spot = float(window["Close"].iloc[-1])

    swing_highs: List[float] = []
    swing_lows: List[float] = []
    for i in range(2, len(window) - 2):
        if highs[i] >= highs[i - 1] and highs[i] >= highs[i - 2] and highs[i] >= highs[i + 1] and highs[i] >= highs[i + 2]:
            swing_highs.append(round(float(highs[i]), 1))
        if lows[i] <= lows[i - 1] and lows[i] <= lows[i - 2] and lows[i] <= lows[i + 1] and lows[i] <= lows[i + 2]:
            swing_lows.append(round(float(lows[i]), 1))

    structure = "Sideways / Range Consolidation"
    struct_score = 0.0
    if len(swing_highs) >= 2 and len(swing_lows) >= 2:
        hh = swing_highs[-1] > swing_highs[-2]
        hl = swing_lows[-1] > swing_lows[-2]
        lh = swing_highs[-1] < swing_highs[-2]
        ll = swing_lows[-1] < swing_lows[-2]
        if hh and hl:
            structure = "Higher Highs & Higher Lows (Bullish Uptrend)"
            struct_score = 28.0
        elif lh and ll:
            structure = "Lower Highs & Lower Lows (Bearish Downtrend)"
            struct_score = -28.0
        elif hl and lh:
            structure = "Symmetrical Triangle / Tightening Range"
            struct_score = 0.0
        elif hh and ll:
            structure = "Broadening / Volatile Expansion"
            struct_score = 0.0
        elif hl:
            structure = "Higher Lows Forming (Accumulation Bias)"
            struct_score = 14.0
        elif lh:
            structure = "Lower Highs Forming (Distribution Bias)"
            struct_score = -14.0

    # Key support & resistance levels around spot
    supports = sorted({s for s in swing_lows if s < spot}, reverse=True)[:3]
    resistances = sorted({r for r in swing_highs if r > spot})[:3]
    return structure, struct_score, supports, resistances


def _compute_pivots(df: pd.DataFrame) -> PivotLevels:
    last = df.iloc[-1]
    h = float(last["High"])
    l = float(last["Low"])
    c = float(last["Close"])
    p = (h + l + c) / 3.0
    bc = (h + l) / 2.0
    tc = (p - bc) + p
    low_cpr, high_cpr = min(bc, tc), max(bc, tc)
    cpr_width_pct = round(((high_cpr - low_cpr) / max(c, 1.0)) * 100, 3)

    if cpr_width_pct <= 0.25:
        cpr_type = "Narrow CPR (High Trending Day Probability)"
    elif cpr_width_pct >= 0.65:
        cpr_type = "Wide CPR (Sideways / Mean-Reverting Probability)"
    else:
        cpr_type = "Average CPR (Normal Directional Range)"

    r1 = 2 * p - l
    s1 = 2 * p - h
    r2 = p + (h - l)
    s2 = p - (h - l)
    r3 = h + 2 * (p - l)
    s3 = l - 2 * (h - p)

    return PivotLevels(
        pivot=round(p, 1),
        bc=round(low_cpr, 1),
        tc=round(high_cpr, 1),
        cpr_width_pct=cpr_width_pct,
        cpr_type=cpr_type,
        r1=round(r1, 1),
        r2=round(r2, 1),
        r3=round(r3, 1),
        s1=round(s1, 1),
        s2=round(s2, 1),
        s3=round(s3, 1),
        pdh=round(h, 1),
        pdl=round(l, 1),
        pdc=round(c, 1),
    )


def _analyze_pa(index_name: str, df: pd.DataFrame | None) -> IndexPriceActionReport:
    if df is None or df.empty or len(df) < 10:
        return IndexPriceActionReport(index_name=index_name)

    spot = round(float(df["Close"].iloc[-1]), 2)
    pivots = _compute_pivots(df)
    patterns, pat_score = _detect_candlestick_patterns(df)
    structure, struct_score, supports, resistances = _detect_swings_and_sr(df)

    # Include pivot S1/S2 and R1/R2 if swing lists are sparse
    if len(supports) < 2:
        supports = sorted(set(supports + [pivots.pdl, pivots.s1, pivots.s2]), reverse=True)[:3]
    if len(resistances) < 2:
        resistances = sorted(set(resistances + [pivots.pdh, pivots.r1, pivots.r2]))[:3]

    # Close position within previous session range & vs 5-day high/low
    last = df.iloc[-1]
    prev = df.iloc[-2]
    last_rng = max(float(last["High"]) - float(last["Low"]), 1.0)
    close_loc = (float(last["Close"]) - float(last["Low"])) / last_rng  # 0..1

    # Gap analysis on latest session
    gap_pct = ((float(last["Open"]) - float(prev["Close"])) / max(float(prev["Close"]), 1.0)) * 100
    if gap_pct >= 0.4:
        gap_context = f"Opened Gap Up ({gap_pct:+.2f}%) & closed {'strong' if close_loc >= 0.55 else 'off highs'}"
    elif gap_pct <= -0.4:
        gap_context = f"Opened Gap Down ({gap_pct:+.2f}%) & closed {'recovering' if close_loc >= 0.55 else 'weak'}"
    else:
        gap_context = f"Flat open ({gap_pct:+.2f}%); closed in {'upper' if close_loc >= 0.6 else ('lower' if close_loc <= 0.4 else 'middle')} range ({int(close_loc*100)}%)"

    # Breakout / breakdown proximity
    five_d_high = float(df["High"].iloc[-6:-1].max())
    five_d_low = float(df["Low"].iloc[-6:-1].min())
    loc_score = (close_loc - 0.5) * 28.0
    breakout_score = 0.0
    setup_notes: List[str] = [pivots.cpr_type]

    if spot >= five_d_high * 0.997:
        breakout_score += 18.0
        setup_notes.append(f"Trading at/above 5-day breakout zone ({five_d_high:,.1f}) — watch follow-through above PDH {pivots.pdh:,.1f}.")
    elif spot <= five_d_low * 1.003:
        breakout_score -= 18.0
        setup_notes.append(f"Pressing 5-day breakdown zone ({five_d_low:,.1f}) — watch weakness below PDL {pivots.pdl:,.1f}.")
    else:
        setup_notes.append(f"Key breakout trigger above PDH {pivots.pdh:,.1f}; breakdown trigger below PDL {pivots.pdl:,.1f}.")

    if spot > pivots.tc:
        setup_notes.append(f"Price closed above Daily CPR ({pivots.bc:,.1f}–{pivots.tc:,.1f}) — buyers hold edge if CPR defends.")
        loc_score += 8.0
    elif spot < pivots.bc:
        setup_notes.append(f"Price closed below Daily CPR ({pivots.bc:,.1f}–{pivots.tc:,.1f}) — sellers control bounces toward CPR.")
        loc_score -= 8.0
    else:
        setup_notes.append(f"Price sitting inside CPR ({pivots.bc:,.1f}–{pivots.tc:,.1f}) — wait for decisive break of TC/BC.")

    total_score = round(max(-100.0, min(100.0, pat_score + struct_score + loc_score + breakout_score)), 1)
    sentiment = sentiment_from_score(total_score, pos_thresh=14.0, neg_thresh=-14.0)

    return IndexPriceActionReport(
        index_name=index_name,
        spot_price=spot,
        sentiment=sentiment,
        score=total_score,
        market_structure=structure,
        gap_context=gap_context,
        candlestick_patterns=patterns,
        key_supports=supports,
        key_resistances=resistances,
        pivots=pivots,
        setup_notes=setup_notes,
    )
