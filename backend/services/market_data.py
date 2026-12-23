"""Market data service powered by Yahoo Finance — focused strictly on NIFTY 50, Global & Commodities."""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple
import httpx
import numpy as np
import pandas as pd
import yfinance as yf

from backend.config import COMMODITY_TICKERS, GLOBAL_TICKERS, NIFTY50_STOCKS, to_yf_symbol

logger = logging.getLogger(__name__)


def _extract_ticker_df(batch_df: pd.DataFrame, ticker: str, single_ticker: bool = False) -> pd.DataFrame:
    if batch_df is None or batch_df.empty:
        return pd.DataFrame()
    if single_ticker:
        if isinstance(batch_df.columns, pd.MultiIndex):
            batch_df = batch_df.copy()
            batch_df.columns = batch_df.columns.get_level_values(0)
        return batch_df.dropna(how="all")
    if isinstance(batch_df.columns, pd.MultiIndex):
        if ticker in batch_df.columns.get_level_values(0):
            return batch_df[ticker].dropna(how="all")
        if ticker in batch_df.columns.get_level_values(1):
            return batch_df.xs(ticker, axis=1, level=1).dropna(how="all")
    return pd.DataFrame()


def compute_rsi(series: pd.Series, period: int = 14) -> Optional[float]:
    if series is None or len(series) < period + 2:
        return None
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    val = (100 - (100 / (1 + rs))).iloc[-1]
    return round(float(val), 2) if pd.notna(val) else None


class MarketDataStore:
    """Holds NIFTY 50 constituents, Global/Commodity & NIFTY index OHLCV for a single run."""

    def __init__(self) -> None:
        self.equity_dfs: Dict[str, pd.DataFrame] = {}
        self.groww_live_stocks: Dict[str, Dict[str, float]] = {}
        self.global_dfs: Dict[str, pd.DataFrame] = {}
        self.commodity_dfs: Dict[str, pd.DataFrame] = {}
        self.nifty_daily: Optional[pd.DataFrame] = None
        self.nifty_intraday: Optional[pd.DataFrame] = None

    async def _fetch_groww_live_stocks(self, symbols: List[str]) -> Dict[str, Dict[str, float]]:
        """Fetch live LTP & dayChangePerc for all 50 Nifty stocks directly from Groww."""
        sem = asyncio.Semaphore(15)
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "application/json",
        }
        out: Dict[str, Dict[str, float]] = {}

        async with httpx.AsyncClient(headers=headers, timeout=6.0) as client:
            async def fetch_one(sym: str) -> None:
                async with sem:
                    try:
                        url = f"https://groww.in/v1/api/stocks_data/v1/tr_live_prices/exchange/NSE/segment/CASH/{sym}/latest"
                        r = await client.get(url)
                        if r.status_code == 200:
                            d = r.json()
                            ltp = d.get("ltp") or d.get("close")
                            if ltp:
                                out[sym] = {
                                    "ltp": round(float(ltp), 2),
                                    "change_pct": round(float(d.get("dayChangePerc") or 0.0), 2),
                                }
                    except Exception:
                        pass

            await asyncio.gather(*(fetch_one(s) for s in symbols))
        return out

    async def preload_all(self) -> None:
        nifty_syms = [s["symbol"] for s in NIFTY50_STOCKS]

        def _fetch_equities() -> Dict[str, pd.DataFrame]:
            yf_map = {to_yf_symbol(sym): sym for sym in nifty_syms}
            tickers = list(yf_map.keys())
            res: Dict[str, pd.DataFrame] = {}
            try:
                raw = yf.download(
                    tickers=tickers,
                    period="3mo",
                    interval="1d",
                    group_by="ticker",
                    auto_adjust=True,
                    progress=False,
                    threads=True,
                )
                for yf_sym, nse_sym in yf_map.items():
                    df = _extract_ticker_df(raw, yf_sym, single_ticker=len(tickers) == 1)
                    if not df.empty:
                        res[nse_sym] = df
            except Exception as exc:
                logger.warning("Batch equity download error: %s", exc)

            for nse_sym, alt_yf in {"ETERNAL": "ZOMATO.NS", "TATAMOTORS": "TMPV.NS"}.items():
                if nse_sym not in res:
                    try:
                        alt = yf.download(alt_yf, period="3mo", interval="1d", auto_adjust=True, progress=False)
                        if alt is not None and not alt.empty:
                            if isinstance(alt.columns, pd.MultiIndex):
                                alt.columns = alt.columns.get_level_values(0)
                            res[nse_sym] = alt.dropna(how="all")
                    except Exception:
                        pass
            return res

        def _fetch_global_and_commodities() -> Tuple[Dict[str, pd.DataFrame], Dict[str, pd.DataFrame]]:
            g_tickers = list(GLOBAL_TICKERS.keys())
            c_tickers = list(COMMODITY_TICKERS.keys())
            g_res, c_res = {}, {}
            try:
                raw = yf.download(
                    tickers=g_tickers + c_tickers,
                    period="3mo",
                    interval="1d",
                    group_by="ticker",
                    auto_adjust=True,
                    progress=False,
                    threads=True,
                )
                for t in g_tickers:
                    df = _extract_ticker_df(raw, t)
                    if not df.empty:
                        g_res[t] = df
                for t in c_tickers:
                    df = _extract_ticker_df(raw, t)
                    if not df.empty:
                        c_res[t] = df
            except Exception as exc:
                logger.warning("Global/commodity download error: %s", exc)
            return g_res, c_res

        def _fetch_nifty_index() -> Tuple[Optional[pd.DataFrame], Optional[pd.DataFrame]]:
            daily, intra = None, None
            try:
                d_df = yf.download("^NSEI", period="1y", interval="1d", auto_adjust=False, progress=False)
                if d_df is not None and not d_df.empty:
                    if isinstance(d_df.columns, pd.MultiIndex):
                        d_df.columns = d_df.columns.get_level_values(0)
                    daily = d_df.dropna(subset=["Close"])
            except Exception as exc:
                logger.warning("NIFTY daily error: %s", exc)
            try:
                i_df = yf.download("^NSEI", period="5d", interval="15m", auto_adjust=False, progress=False)
                if i_df is not None and not i_df.empty:
                    if isinstance(i_df.columns, pd.MultiIndex):
                        i_df.columns = i_df.columns.get_level_values(0)
                    intra = i_df.dropna(subset=["Close"])
            except Exception as exc:
                logger.warning("NIFTY intraday error: %s", exc)
            return daily, intra

        equities, groww_live, (globals_d, comm_d), (n_daily, n_intra) = await asyncio.gather(
            asyncio.to_thread(_fetch_equities),
            self._fetch_groww_live_stocks(nifty_syms),
            asyncio.to_thread(_fetch_global_and_commodities),
            asyncio.to_thread(_fetch_nifty_index),
        )
        self.equity_dfs = equities
        self.groww_live_stocks = groww_live
        self.global_dfs = globals_d
        self.commodity_dfs = comm_d
        self.nifty_daily = n_daily
        self.nifty_intraday = n_intra

    def get_stock_metrics(self, symbol: str) -> Dict[str, Optional[float]]:
        live = self.groww_live_stocks.get(symbol)
        df = self.equity_dfs.get(symbol)
        if df is None or df.empty or "Close" not in df.columns:
            return {
                "last_price": live["ltp"] if live else None,
                "change_pct": live["change_pct"] if live else None,
                "five_day_change_pct": None,
                "volume_ratio": None,
                "rsi_14": None,
            }
        close = df["Close"].dropna()
        if close.empty:
            return {
                "last_price": live["ltp"] if live else None,
                "change_pct": live["change_pct"] if live else None,
                "five_day_change_pct": None,
                "volume_ratio": None,
                "rsi_14": None,
            }
        last_price = live["ltp"] if live else round(float(close.iloc[-1]), 2)
        chg = (
            live["change_pct"]
            if live
            else (
                round(((float(close.iloc[-1]) - float(close.iloc[-2])) / float(close.iloc[-2])) * 100, 2)
                if len(close) >= 2 and float(close.iloc[-2]) != 0
                else None
            )
        )
        chg5 = round(((float(close.iloc[-1]) - float(close.iloc[-6])) / float(close.iloc[-6])) * 100, 2) if len(close) >= 6 and float(close.iloc[-6]) != 0 else None
        vol_ratio = None
        if "Volume" in df.columns:
            vol = df["Volume"].dropna()
            if len(vol) >= 20:
                avg = float(vol.iloc[-21:-1].mean())
                if avg > 0:
                    vol_ratio = round(float(vol.iloc[-1]) / avg, 2)
        return {
            "last_price": last_price,
            "change_pct": chg,
            "five_day_change_pct": chg5,
            "volume_ratio": vol_ratio,
            "rsi_14": compute_rsi(close, 14),
        }

    def get_ticker_snapshot(self, df: Optional[pd.DataFrame]) -> Dict[str, Optional[float]]:
        if df is None or df.empty or "Close" not in df.columns:
            return {"price": None, "change_pct": None, "five_day_change_pct": None, "rsi_14": None, "volume_ratio": None}
        close = df["Close"].dropna()
        if close.empty:
            return {"price": None, "change_pct": None, "five_day_change_pct": None, "rsi_14": None, "volume_ratio": None}
        price = round(float(close.iloc[-1]), 2)
        chg = round(((float(close.iloc[-1]) - float(close.iloc[-2])) / float(close.iloc[-2])) * 100, 2) if len(close) >= 2 and float(close.iloc[-2]) != 0 else None
        chg5 = round(((float(close.iloc[-1]) - float(close.iloc[-6])) / float(close.iloc[-6])) * 100, 2) if len(close) >= 6 and float(close.iloc[-6]) != 0 else None
        vol_ratio = None
        if "Volume" in df.columns:
            vol = df["Volume"].dropna()
            if len(vol) >= 20:
                avg = float(vol.iloc[-21:-1].mean())
                if avg > 0:
                    vol_ratio = round(float(vol.iloc[-1]) / avg, 2)
        return {"price": price, "change_pct": chg, "five_day_change_pct": chg5, "rsi_14": compute_rsi(close, 14), "volume_ratio": vol_ratio}
