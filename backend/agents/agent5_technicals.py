"""Technical indicator calculation engine for NIFTY 50 and BANK NIFTY (used by Agent 3)."""

from typing import List, Tuple
import numpy as np
import pandas as pd

from backend.models import (
    CandlePoint,
    IndexTechnicalReport,
    IndicatorSignal,
    Sentiment,
)
from backend.services.sentiment_nlp import sentiment_from_score


def _ema(s: pd.Series, span: int) -> pd.Series:
    return s.ewm(span=span, adjust=False).mean()


def _atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high, low, close = df["High"], df["Low"], df["Close"]
    tr = pd.concat(
        [
            high - low,
            (high - close.shift(1)).abs(),
            (low - close.shift(1)).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def _adx(df: pd.DataFrame, period: int = 14) -> Tuple[float, float, float]:
    high, low, close = df["High"], df["Low"], df["Close"]
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    atr = _atr(df, period).replace(0, np.nan)
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr
    dx = (100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan))
    adx = dx.ewm(alpha=1 / period, adjust=False).mean()
    return (
        round(float(adx.iloc[-1]), 1) if pd.notna(adx.iloc[-1]) else 20.0,
        round(float(plus_di.iloc[-1]), 1) if pd.notna(plus_di.iloc[-1]) else 20.0,
        round(float(minus_di.iloc[-1]), 1) if pd.notna(minus_di.iloc[-1]) else 20.0,
    )


def _supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> Tuple[str, float]:
    hl2 = (df["High"] + df["Low"]) / 2.0
    atr = _atr(df, period)
    upper = (hl2 + multiplier * atr).to_numpy(dtype=float)
    lower = (hl2 - multiplier * atr).to_numpy(dtype=float)
    close = df["Close"].to_numpy(dtype=float)
    n = len(df)
    direction = np.ones(n, dtype=int)  # 1 = bullish, -1 = bearish
    final_upper = upper.copy()
    final_lower = lower.copy()

    for i in range(1, n):
        if np.isnan(final_upper[i]) or np.isnan(final_lower[i]):
            continue
        if final_lower[i] > final_lower[i - 1] or close[i - 1] < final_lower[i - 1]:
            final_lower[i] = final_lower[i]
        else:
            final_lower[i] = final_lower[i - 1]

        if final_upper[i] < final_upper[i - 1] or close[i - 1] > final_upper[i - 1]:
            final_upper[i] = final_upper[i]
        else:
            final_upper[i] = final_upper[i - 1]

        if direction[i - 1] == 1:
            direction[i] = -1 if close[i] < final_lower[i] else 1
        else:
            direction[i] = 1 if close[i] > final_upper[i] else -1

    is_bull = direction[-1] == 1
    level = float(final_lower[-1] if is_bull else final_upper[-1])
    return ("Bullish" if is_bull else "Bearish"), round(level, 2)


def _analyze_index(
    index_name: str,
    symbol: str,
    daily_df: pd.DataFrame | None,
    intraday_df: pd.DataFrame | None,
) -> IndexTechnicalReport:
    if daily_df is None or daily_df.empty or len(daily_df) < 30:
        return IndexTechnicalReport(
            index_name=index_name,
            symbol=symbol,
            intraday_summary="Insufficient historical data available",
        )

    df = daily_df.copy()
    close = df["Close"]
    spot = round(float(close.iloc[-1]), 2)
    prev_close = float(close.iloc[-2]) if len(close) >= 2 else spot
    chg_pct = round(((spot - prev_close) / prev_close) * 100, 2) if prev_close else 0.0

    ema9 = _ema(close, 9)
    ema20 = _ema(close, 20)
    ema50 = _ema(close, 50)
    sma200 = close.rolling(200).mean() if len(close) >= 200 else close.rolling(min(len(close), 100)).mean()

    # RSI (14)
    delta = close.diff()
    gain = delta.clip(lower=0.0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0.0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi_series = 100 - (100 / (1 + (gain / loss.replace(0, np.nan))))
    rsi_val = round(float(rsi_series.iloc[-1]), 1)

    # MACD (12, 26, 9)
    macd_line = _ema(close, 12) - _ema(close, 26)
    signal_line = _ema(macd_line, 9)
    macd_hist = macd_line - signal_line
    macd_v = round(float(macd_line.iloc[-1]), 2)
    sig_v = round(float(signal_line.iloc[-1]), 2)
    hist_v = round(float(macd_hist.iloc[-1]), 2)
    hist_prev = float(macd_hist.iloc[-2]) if len(macd_hist) >= 2 else hist_v

    # Bollinger Bands (20, 2)
    bb_mid = close.rolling(20).mean()
    bb_std = close.rolling(20).std()
    bb_up = float((bb_mid + 2 * bb_std).iloc[-1])
    bb_lo = float((bb_mid - 2 * bb_std).iloc[-1])
    bb_pos = (spot - bb_lo) / max(bb_up - bb_lo, 1.0)

    # Stochastic (14, 3)
    low14 = df["Low"].rolling(14).min()
    high14 = df["High"].rolling(14).max()
    stoch_k = 100 * (close - low14) / (high14 - low14).replace(0, np.nan)
    stoch_d = stoch_k.rolling(3).mean()
    sk_val = round(float(stoch_k.iloc[-1]), 1) if pd.notna(stoch_k.iloc[-1]) else 50.0
    sd_val = round(float(stoch_d.iloc[-1]), 1) if pd.notna(stoch_d.iloc[-1]) else 50.0

    # ADX + ATR + Supertrend
    adx_val, plus_di, minus_di = _adx(df, 14)
    atr_series = _atr(df, 14)
    atr_val = round(float(atr_series.iloc[-1]), 2)
    atr_pct = round((atr_val / spot) * 100, 2) if spot else 0.0
    st_dir, st_level = _supertrend(df, 10, 3.0)

    indicators: List[IndicatorSignal] = []
    score = 0.0

    # 1. EMA 9/20 Short-Term Alignment (weight 16)
    e9, e20, e50 = float(ema9.iloc[-1]), float(ema20.iloc[-1]), float(ema50.iloc[-1])
    s200 = float(sma200.iloc[-1]) if pd.notna(sma200.iloc[-1]) else e50
    if spot > e9 > e20:
        s_ema = "Positive"
        score += 16
        d_ema = f"Price ({spot:,.1f}) stacked bullishly above EMA9 ({e9:,.1f}) & EMA20 ({e20:,.1f})"
    elif spot < e9 < e20:
        s_ema = "Negative"
        score -= 16
        d_ema = f"Price ({spot:,.1f}) below EMA9 ({e9:,.1f}) & EMA20 ({e20:,.1f}) — bearish short-term"
    else:
        s_ema = "Neutral"
        d_ema = f"Consolidating around EMA9 ({e9:,.1f}) & EMA20 ({e20:,.1f})"
    indicators.append(IndicatorSignal(name="EMA 9 / 20 Stack", value=f"{e9:,.0f} / {e20:,.0f}", signal=s_ema, detail=d_ema))

    # 2. EMA 50 / SMA 200 Medium-Long Trend (weight 14)
    if spot > e50 and spot > s200:
        s_lt = "Positive"
        score += 14
        d_lt = f"Above both 50 EMA ({e50:,.0f}) & 200 SMA ({s200:,.0f}) — primary uptrend"
    elif spot < e50 and spot < s200:
        s_lt = "Negative"
        score -= 14
        d_lt = f"Below both 50 EMA ({e50:,.0f}) & 200 SMA ({s200:,.0f}) — primary downtrend"
    else:
        s_lt = "Neutral"
        d_lt = f"Mixed vs 50 EMA ({e50:,.0f}) & 200 SMA ({s200:,.0f})"
    indicators.append(IndicatorSignal(name="50 EMA / 200 SMA", value=f"{e50:,.0f} / {s200:,.0f}", signal=s_lt, detail=d_lt))

    # 3. RSI (14) (weight 15)
    if 55 <= rsi_val <= 74:
        s_rsi = "Positive"
        score += 15
        d_rsi = f"Bullish momentum zone ({rsi_val})"
    elif rsi_val > 74:
        s_rsi = "Neutral"
        score += 4
        d_rsi = f"Overbought ({rsi_val}) — strong trend but watch pullback risk"
    elif 26 <= rsi_val <= 45:
        s_rsi = "Negative"
        score -= 15
        d_rsi = f"Bearish momentum zone ({rsi_val})"
    elif rsi_val < 26:
        s_rsi = "Neutral"
        score -= 4
        d_rsi = f"Oversold ({rsi_val}) — sharp bounce/short-covering possible"
    else:
        s_rsi = "Neutral"
        d_rsi = f"Neutral range ({rsi_val})"
    indicators.append(IndicatorSignal(name="RSI (14)", value=f"{rsi_val}", signal=s_rsi, detail=d_rsi))

    # 4. MACD (12,26,9) (weight 15)
    if macd_v > sig_v and hist_v >= hist_prev:
        s_macd = "Positive"
        score += 15
        d_macd = f"MACD above Signal with expanding bullish histogram ({hist_v:+.1f})"
    elif macd_v < sig_v and hist_v <= hist_prev:
        s_macd = "Negative"
        score -= 15
        d_macd = f"MACD below Signal with widening bearish histogram ({hist_v:+.1f})"
    elif macd_v > sig_v:
        s_macd = "Positive"
        score += 8
        d_macd = f"MACD positive above Signal (hist {hist_v:+.1f})"
    elif macd_v < sig_v:
        s_macd = "Negative"
        score -= 8
        d_macd = f"MACD below Signal (hist {hist_v:+.1f})"
    else:
        s_macd = "Neutral"
        d_macd = "MACD flat at Signal crossover"
    indicators.append(IndicatorSignal(name="MACD (12,26,9)", value=f"{macd_v:+.1f} / {sig_v:+.1f}", signal=s_macd, detail=d_macd))

    # 5. Supertrend (10,3) (weight 16)
    if st_dir == "Bullish":
        s_st: Sentiment = "Positive"
        score += 16
        d_st = f"Bullish trend intact; trailing stop support at {st_level:,.1f}"
    else:
        s_st = "Negative"
        score -= 16
        d_st = f"Bearish trend active; overhead resistance at {st_level:,.1f}"
    indicators.append(IndicatorSignal(name="Supertrend (10,3)", value=f"{st_dir} @ {st_level:,.0f}", signal=s_st, detail=d_st))

    # 6. ADX (14) Trend Strength + DI (weight 12)
    trend_strength = "Strong" if adx_val >= 25 else ("Developing" if adx_val >= 18 else "Weak / Sideways")
    if adx_val >= 18 and plus_di > minus_di:
        s_adx: Sentiment = "Positive"
        score += 12 if adx_val >= 25 else 7
        d_adx = f"{trend_strength} trend led by buyers (+DI {plus_di} > -DI {minus_di})"
    elif adx_val >= 18 and minus_di > plus_di:
        s_adx = "Negative"
        score -= 12 if adx_val >= 25 else 7
        d_adx = f"{trend_strength} trend led by sellers (-DI {minus_di} > +DI {plus_di})"
    else:
        s_adx = "Neutral"
        d_adx = f"Low trend strength (ADX {adx_val}) — choppy / range-bound regime"
    indicators.append(IndicatorSignal(name="ADX (14) + DI", value=f"{adx_val} (+{plus_di}/-{minus_di})", signal=s_adx, detail=d_adx))

    # 7. Bollinger Bands (20,2) (weight 6)
    if bb_pos >= 0.65:
        s_bb: Sentiment = "Positive"
        score += 6
        d_bb = f"Trading in upper band zone ({int(bb_pos * 100)}% of band; Upper {bb_up:,.0f})"
    elif bb_pos <= 0.35:
        s_bb = "Negative"
        score -= 6
        d_bb = f"Trading in lower band zone ({int(bb_pos * 100)}% of band; Lower {bb_lo:,.0f})"
    else:
        s_bb = "Neutral"
        d_bb = f"Mid-band consolidation ({bb_lo:,.0f} – {bb_up:,.0f})"
    indicators.append(IndicatorSignal(name="Bollinger (20,2)", value=f"{int(bb_pos * 100)}% band", signal=s_bb, detail=d_bb))

    # 8. Stochastic (14,3) (weight 6)
    if sk_val > sd_val and sk_val > 50:
        s_sk: Sentiment = "Positive"
        score += 6
        d_sk = f"Bullish %K ({sk_val}) above %D ({sd_val})"
    elif sk_val < sd_val and sk_val < 50:
        s_sk = "Negative"
        score -= 6
        d_sk = f"Bearish %K ({sk_val}) below %D ({sd_val})"
    else:
        s_sk = "Neutral"
        d_sk = f"Balanced oscillator (%K {sk_val}, %D {sd_val})"
    indicators.append(IndicatorSignal(name="Stochastic (14,3)", value=f"{sk_val} / {sd_val}", signal=s_sk, detail=d_sk))

    # 9. Full 15m Intraday Candle Analysis (Indicators + Patterns + 50-Candle Chart)
    intraday_summary = "15m intraday data unavailable; using daily timeframe."
    i15_indicators: List[IndicatorSignal] = []
    i15_patterns: List[str] = []
    i15_chart: List[CandlePoint] = []
    i15_score = 0.0
    i15_sent: Sentiment = "Neutral"

    if intraday_df is not None and len(intraday_df) >= 20:
        idf = intraday_df.copy()
        ic = idf["Close"]
        i_e9_s = _ema(ic, 9)
        i_e20_s = _ema(ic, 20)
        i_e50_s = _ema(ic, 50)
        i_last = round(float(ic.iloc[-1]), 2)
        i_e9 = float(i_e9_s.iloc[-1])
        i_e20 = float(i_e20_s.iloc[-1])

        # 15m EMA 9/20
        if i_last > i_e9 > i_e20:
            i15_score += 28
            i15_indicators.append(IndicatorSignal(name="15m EMA 9 / 20", value=f"{i_e9:,.0f} / {i_e20:,.0f}", signal="Positive", detail=f"15m bullish stack: {i_last:,.1f} > EMA9 > EMA20"))
        elif i_last < i_e9 < i_e20:
            i15_score -= 28
            i15_indicators.append(IndicatorSignal(name="15m EMA 9 / 20", value=f"{i_e9:,.0f} / {i_e20:,.0f}", signal="Negative", detail=f"15m bearish stack: {i_last:,.1f} < EMA9 < EMA20"))
        else:
            i15_indicators.append(IndicatorSignal(name="15m EMA 9 / 20", value=f"{i_e9:,.0f} / {i_e20:,.0f}", signal="Neutral", detail="15m price consolidating around EMA 9/20"))

        # 15m RSI (14)
        id_d = ic.diff()
        ig = id_d.clip(lower=0.0).ewm(alpha=1 / 14, adjust=False).mean()
        il = (-id_d.clip(upper=0.0)).ewm(alpha=1 / 14, adjust=False).mean()
        irsi = round(float((100 - (100 / (1 + ig / il.replace(0, np.nan)))).iloc[-1]), 1)
        if 55 <= irsi <= 74:
            i15_score += 22
            i15_indicators.append(IndicatorSignal(name="15m RSI (14)", value=f"{irsi}", signal="Positive", detail=f"Bullish 15m momentum ({irsi})"))
        elif 26 <= irsi <= 45:
            i15_score -= 22
            i15_indicators.append(IndicatorSignal(name="15m RSI (14)", value=f"{irsi}", signal="Negative", detail=f"Bearish 15m momentum ({irsi})"))
        else:
            i15_indicators.append(IndicatorSignal(name="15m RSI (14)", value=f"{irsi}", signal="Neutral", detail=f"15m RSI in {'overbought' if irsi > 74 else ('oversold' if irsi < 26 else 'neutral')} zone ({irsi})"))

        # 15m MACD (12, 26, 9)
        imacd = _ema(ic, 12) - _ema(ic, 26)
        isig = _ema(imacd, 9)
        ihist = float((imacd - isig).iloc[-1])
        ihist_p = float((imacd - isig).iloc[-2]) if len(imacd) >= 2 else ihist
        if ihist > 0 and ihist >= ihist_p:
            i15_score += 22
            i15_indicators.append(IndicatorSignal(name="15m MACD (12,26,9)", value=f"Hist {ihist:+.1f}", signal="Positive", detail="15m MACD above signal & expanding"))
        elif ihist < 0 and ihist <= ihist_p:
            i15_score -= 22
            i15_indicators.append(IndicatorSignal(name="15m MACD (12,26,9)", value=f"Hist {ihist:+.1f}", signal="Negative", detail="15m MACD below signal & weakening"))
        else:
            i15_indicators.append(IndicatorSignal(name="15m MACD (12,26,9)", value=f"Hist {ihist:+.1f}", signal="Neutral", detail="15m MACD flattening near crossover"))

        # 15m Supertrend (10, 3)
        ist_dir, ist_lvl = _supertrend(idf, 10, 3.0)
        if ist_dir == "Bullish":
            i15_score += 28
            i15_indicators.append(IndicatorSignal(name="15m Supertrend (10,3)", value=f"Bullish @ {ist_lvl:,.0f}", signal="Positive", detail=f"15m intraday trend bullish above {ist_lvl:,.1f}"))
        else:
            i15_score -= 28
            i15_indicators.append(IndicatorSignal(name="15m Supertrend (10,3)", value=f"Bearish @ {ist_lvl:,.0f}", signal="Negative", detail=f"15m intraday trend bearish below {ist_lvl:,.1f}"))

        # 15m Latest Candle Pattern
        c1, c0 = idf.iloc[-1], idf.iloc[-2]
        o1, h1, l1, cl1 = float(c1["Open"]), float(c1["High"]), float(c1["Low"]), float(c1["Close"])
        o0, h0, l0, cl0 = float(c0["Open"]), float(c0["High"]), float(c0["Low"]), float(c0["Close"])
        b1 = abs(cl1 - o1)
        r1 = max(h1 - l1, 1e-6)
        uw, lw = h1 - max(o1, cl1), min(o1, cl1) - l1
        if cl0 < o0 and cl1 > o1 and cl1 >= o0 and o1 <= cl0:
            i15_patterns.append("15m Bullish Engulfing")
        elif cl0 > o0 and cl1 < o1 and cl1 <= o0 and o1 >= cl0:
            i15_patterns.append("15m Bearish Engulfing")
        if lw >= b1 * 2.0 and b1 / r1 <= 0.35:
            i15_patterns.append("15m Hammer Rejection")
        elif uw >= b1 * 2.0 and b1 / r1 <= 0.35:
            i15_patterns.append("15m Shooting Star")
        if h1 <= h0 and l1 >= l0:
            i15_patterns.append("15m Inside Bar Coil")
        if b1 / r1 >= 0.72:
            i15_patterns.append("15m Bullish Marubozu" if cl1 > o1 else "15m Bearish Marubozu")
        if not i15_patterns:
            i15_patterns.append("15m Green Close" if cl1 >= o1 else "15m Red Close")

        i15_score = round(max(-100.0, min(100.0, i15_score)), 1)
        i15_sent = sentiment_from_score(i15_score, pos_thresh=18.0, neg_thresh=-18.0)
        score += i15_score * 0.14  # Blend 15m momentum into composite technical score
        intraday_summary = f"15m Candles ({i15_sent}, {i15_score:+.0f}): Last {i_last:,.1f}, RSI {irsi}, Supertrend {ist_dir} @ {ist_lvl:,.0f}, Pattern: {i15_patterns[0]}."
        indicators.append(IndicatorSignal(name="15m Intraday Consensus", value=f"{i15_sent} ({i15_score:+.0f})", signal=i15_sent, detail=intraday_summary))

        # Build last 50 15-minute candles for interactive chart
        tail_15 = idf.tail(50)
        e20_15 = i_e20_s.tail(50)
        e50_15 = i_e50_s.tail(50)
        for idx_dt, row in tail_15.iterrows():
            if hasattr(idx_dt, "tz_convert"):
                try:
                    t_local = idx_dt.tz_convert("Asia/Kolkata")
                    t_str = t_local.strftime("%d %b %H:%M")
                except Exception:
                    t_str = idx_dt.strftime("%d %b %H:%M")
            else:
                t_str = str(idx_dt)[-8:-3]
            i15_chart.append(
                CandlePoint(
                    time=t_str,
                    open=round(float(row["Open"]), 2),
                    high=round(float(row["High"]), 2),
                    low=round(float(row["Low"]), 2),
                    close=round(float(row["Close"]), 2),
                    volume=float(row.get("Volume", 0) or 0),
                    ema20=round(float(e20_15.loc[idx_dt]), 2) if pd.notna(e20_15.loc[idx_dt]) else None,
                    ema50=round(float(e50_15.loc[idx_dt]), 2) if pd.notna(e50_15.loc[idx_dt]) else None,
                )
            )

    score = round(max(-100.0, min(100.0, score)), 1)
    sentiment = sentiment_from_score(score, pos_thresh=15.0, neg_thresh=-15.0)

    # Last 45 daily candles for clean interactive chart rendering
    chart_points: List[CandlePoint] = []
    tail_df = df.tail(45)
    e20_tail = ema20.tail(45)
    e50_tail = ema50.tail(45)
    for idx_dt, row in tail_df.iterrows():
        t_str = idx_dt.strftime("%d %b") if hasattr(idx_dt, "strftime") else str(idx_dt)[:10]
        chart_points.append(
            CandlePoint(
                time=t_str,
                open=round(float(row["Open"]), 2),
                high=round(float(row["High"]), 2),
                low=round(float(row["Low"]), 2),
                close=round(float(row["Close"]), 2),
                volume=float(row.get("Volume", 0) or 0),
                ema20=round(float(e20_tail.loc[idx_dt]), 2) if pd.notna(e20_tail.loc[idx_dt]) else None,
                ema50=round(float(e50_tail.loc[idx_dt]), 2) if pd.notna(e50_tail.loc[idx_dt]) else None,
            )
        )

    return IndexTechnicalReport(
        index_name=index_name,
        symbol=symbol,
        spot_price=spot,
        change_pct=chg_pct,
        sentiment=sentiment,
        score=score,
        trend_strength=trend_strength,
        atr_14=atr_val,
        atr_pct=atr_pct,
        indicators=indicators,
        intraday_summary=intraday_summary,
        chart_data=chart_points,
        intraday_15m_sentiment=i15_sent,
        intraday_15m_score=i15_score,
        intraday_15m_indicators=i15_indicators,
        intraday_15m_patterns=i15_patterns,
        chart_data_15m=i15_chart,
    )
