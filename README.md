# RA-Market — 8-Agent Options & Swing Trade Desk (with SQLite Track Record)

A clean, zero-API-key, 8-agent pre-market research & call tracking platform built for **8:30–9:00 AM IST** Indian market preparation (NIFTY 50, BANK NIFTY, Large Cap, Mid Cap & Small Cap).

## Refactored 8-Agent Architecture
- **Step 0 — Auto Outcome Verifier (SQLite)**: On every refresh, checks all past `OPEN` & `TARGET_1_HIT` calls against live daily High/Low prices to verify whether Target 1, Target 2, or Stop Loss was hit first.
- **Agent 1 — Core Index Fundamental Scanner**: Scans all 50 Nifty + 12 Bank Nifty stocks (57 unique companies) for bulk/upcoming orders, major changes, and quarterly results.
- **Agent 2 — Global Macro & Commodities Analyst**: Tracks S&P 500, Nasdaq, Dow, Nikkei, Hang Seng, US10Y, DXY, USD/INR, India VIX, Global News, and Gold & Crude Oil buying/sell-off flows.
- **Agent 3 — Index Technicals & Price Action Analyst**: Multi-timeframe indicators (EMA 9/20/50, SMA 200, RSI, MACD, Supertrend, ADX, BB, ATR, 15m) + pure price action (HH/HL structure, Daily CPR/Pivots, PDH/PDL, candlesticks).
- **Agent 4 — Nifty / Bank Nifty Swing Strategist**: Picks top index constituent swing setups with Entry, Stop Loss, Target 1, Target 2 & full decision details.
- **Agent 5 — Large Cap Swing Specialist**: Scans 24 quality NSE Large Cap leaders for swing trades with Entry, SL, Targets & decision details.
- **Agent 6 — Mid Cap Swing Specialist**: Scans 24 high-liquidity NSE Midcap leaders for swing trades with Entry, SL, Targets & decision details.
- **Agent 7 — Small Cap Swing Specialist**: Scans 24 liquid NSE Smallcap leaders for swing trades with ATR-calibrated SL, Targets & decision details.
- **Agent 8 — Naked Options Strategist**: Combines Agents 1–3 + NSE Option Chain to deliver NIFTY & BANK NIFTY CE/PE calls with Strike, Entry, SL, Targets & full decision breakdown.

## Clean 4-Tab Dashboard
1. **Today's Calls** (One unified tab for ALL actionable calls — Index Options + Nifty/Bank, Large, Mid & Small Cap Swing Picks, each with a **View Decision Details** drawer).
2. **Track Record** (Persistent SQLite history of every call, live win rate, worked vs. SL-hit breakdown, and one-click **Check Live Status Now**).
3. **Market Pulse** (Interactive NIFTY/BANKNIFTY candlestick charts, Indicator Matrix, CPR/Pivot ladder, Global News, Gold & Crude Oil).
4. **Stock Scanner** (Full Nifty 50 & Bank Nifty 3-pillar scanner).

## Run with Docker (Persistent SQLite Storage in `./data`)
```bash
docker compose up -d --build
```
Open **http://127.0.0.1:8000** — your SQLite database (`./data/ra_market.db`) persists across restarts.

## Or Run Locally
```bash
./start.sh
```

> **Disclaimer**: Algorithmic research tool for educational and analytical use only; not SEBI-registered investment advice.
