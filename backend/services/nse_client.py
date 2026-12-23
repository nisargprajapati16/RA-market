"""NSE public data fetcher (corporate announcements & option chain) with Black-Scholes fallback."""

import datetime as dt
import logging
import math
from typing import Any, Dict, List, Optional, Tuple
import httpx

from backend.config import STRIKE_STEPS

logger = logging.getLogger(__name__)

NSE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/option-chain",
}


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def black_scholes_price(
    spot: float,
    strike: float,
    days_to_expiry: float,
    iv_pct: float,
    option_type: str = "CE",
    risk_free_rate: float = 0.065,
) -> float:
    """Compute realistic theoretical option premium when live NSE chain isn't available."""
    if spot <= 0 or strike <= 0:
        return 0.0
    t = max(days_to_expiry, 0.5) / 365.0
    sigma = max(iv_pct, 9.0) / 100.0
    d1 = (math.log(spot / strike) + (risk_free_rate + 0.5 * sigma * sigma) * t) / (sigma * math.sqrt(t))
    d2 = d1 - sigma * math.sqrt(t)
    if option_type == "CE":
        price = spot * _norm_cdf(d1) - strike * math.exp(-risk_free_rate * t) * _norm_cdf(d2)
    else:
        price = strike * math.exp(-risk_free_rate * t) * _norm_cdf(-d2) - spot * _norm_cdf(-d1)
    return round(max(price, 5.0), 1)


def next_expiry_date(index_name: str, now_ist: Optional[dt.datetime] = None) -> Tuple[str, float]:
    """Return upcoming weekly (NIFTY) or monthly (BANKNIFTY) NSE expiry string & days remaining."""
    today = (now_ist or dt.datetime.now()).date()
    if index_name == "NIFTY":
        # Nifty weekly expiry (Thursday = weekday 3; if today is past 3:30 PM on Thu, pick next week)
        days_ahead = (3 - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7 if (now_ist and now_ist.hour >= 15) else 0
        exp = today + dt.timedelta(days=days_ahead)
        return exp.strftime("%d-%b-%Y"), max(days_ahead, 1)

    # Bank Nifty monthly expiry: last Wednesday/Thursday of the current month
    year, month = today.year, today.month
    next_month = dt.date(year + (month // 12), (month % 12) + 1, 1)
    last_day = next_month - dt.timedelta(days=1)
    # Find last Thursday (weekday 3)
    offset = (last_day.weekday() - 3) % 7
    exp = last_day - dt.timedelta(days=offset)
    if exp < today:
        next_m2 = dt.date(next_month.year + (next_month.month // 12), (next_month.month % 12) + 1, 1)
        last_day2 = next_m2 - dt.timedelta(days=1)
        offset2 = (last_day2.weekday() - 3) % 7
        exp = last_day2 - dt.timedelta(days=offset2)
    days_rem = max((exp - today).days, 1)
    return exp.strftime("%d-%b-%Y"), float(days_rem)


def round_to_strike(price: float, index_name: str) -> int:
    step = STRIKE_STEPS.get(index_name, 50)
    return int(round(price / step) * step)


class NSEClient:
    """Fetches NSE public option chain & corporate announcements with graceful fallback."""

    def __init__(self) -> None:
        self._client: Optional[httpx.AsyncClient] = None
        self._primed = False

    async def __aenter__(self) -> "NSEClient":
        self._client = httpx.AsyncClient(headers=NSE_HEADERS, timeout=8.0, follow_redirects=True)
        return self

    async def __aexit__(self, *args) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _prime_cookies(self) -> None:
        if self._primed or not self._client:
            return
        try:
            await self._client.get("https://www.nseindia.com")
            self._primed = True
        except Exception as exc:
            logger.debug("NSE cookie prime failed: %s", exc)

    async def fetch_corporate_announcements(self) -> Dict[str, List[Dict[str, str]]]:
        """Fetch recent NSE corporate announcements indexed by symbol."""
        if not self._client:
            return {}
        await self._prime_cookies()
        by_symbol: Dict[str, List[Dict[str, str]]] = {}
        try:
            today = dt.date.today()
            from_d = (today - dt.timedelta(days=5)).strftime("%d-%m-%Y")
            to_d = today.strftime("%d-%m-%Y")
            url = (
                f"https://www.nseindia.com/api/corporate-announcements"
                f"?index=equities&from_date={from_d}&to_date={to_d}"
            )
            resp = await self._client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    for row in data[:400]:
                        sym = (row.get("symbol") or "").upper()
                        desc = row.get("desc") or row.get("attchmntText") or ""
                        dt_str = row.get("an_dt") or ""
                        if sym and desc:
                            by_symbol.setdefault(sym, []).append(
                                {"title": f"[NSE Filing] {desc}", "date": dt_str, "link": row.get("attchmntFile") or ""}
                            )
        except Exception as exc:
            logger.debug("NSE announcements unavailable: %s", exc)
        return by_symbol

    async def fetch_groww_nifty_spot(self) -> Optional[Dict[str, Any]]:
        """Fetch live NIFTY 50 spot OHLC from Groww (groww.in/indices/nifty)."""
        if not self._client:
            return None
        try:
            url = "https://groww.in/v1/api/stocks_data/v1/accord_points/exchange/NSE/segment/CASH/latest_indices_ohlc/NIFTY"
            resp = await self._client.get(url, headers={"User-Agent": NSE_HEADERS["User-Agent"], "Accept": "application/json"})
            if resp.status_code == 200:
                d = resp.json()
                if d.get("value"):
                    return {
                        "spot": round(float(d["value"]), 2),
                        "open": round(float(d.get("open") or 0), 2),
                        "high": round(float(d.get("high") or 0), 2),
                        "low": round(float(d.get("low") or 0), 2),
                        "close": round(float(d.get("close") or 0), 2),
                        "change_pct": round(float(d.get("dayChangePerc") or 0), 2),
                        "vwap": round(float(d.get("vwapPrice") or 0), 2),
                        "source": "Live Groww (groww.in/indices/nifty)",
                    }
        except Exception as exc:
            logger.debug("Groww NIFTY spot fetch failed: %s", exc)
        return None

    async def fetch_groww_option_chain(self) -> Optional[Dict[str, Any]]:
        """Fetch live NIFTY 50 option chain from Groww (groww.in/options/nifty)."""
        if not self._client:
            return None
        try:
            spot_info = await self.fetch_groww_nifty_spot()
            url = "https://groww.in/v1/api/option_chain_service/v1/option_chain/nifty"
            resp = await self._client.get(url, headers={"User-Agent": NSE_HEADERS["User-Agent"], "Accept": "application/json"})
            if resp.status_code != 200:
                return None
            payload = resp.json()
            oc = payload.get("optionChain") or {}
            chains = oc.get("optionChains") or []
            if not chains:
                return None

            exp_dto = oc.get("expiryDetailsDto") or {}
            raw_expiry = exp_dto.get("currentExpiry") or ""
            try:
                expiry_fmt = dt.datetime.strptime(raw_expiry, "%Y-%m-%d").strftime("%d-%b-%Y")
            except Exception:
                expiry_fmt = raw_expiry or next_expiry_date("NIFTY")[0]
            lot_size = int(exp_dto.get("expiryLotSize") or 65)
            underlying = float(spot_info["spot"]) if spot_info else 0.0

            tot_ce_oi = 0
            tot_pe_oi = 0
            max_ce_oi = (-1, 0)
            max_pe_oi = (-1, 0)
            strikes_map: Dict[int, Dict[str, Any]] = {}

            for row in chains:
                strike = int(round(float(row.get("strikePrice") or 0) / 100.0))
                if strike <= 0:
                    continue
                ce = row.get("callOption") or {}
                pe = row.get("putOption") or {}
                ce_oi = int(ce.get("openInterest") or 0)
                pe_oi = int(pe.get("openInterest") or 0)
                tot_ce_oi += ce_oi
                tot_pe_oi += pe_oi
                if ce_oi > max_ce_oi[0]:
                    max_ce_oi = (ce_oi, strike)
                if pe_oi > max_pe_oi[0]:
                    max_pe_oi = (pe_oi, strike)
                strikes_map[strike] = {
                    "ce_ltp": float(ce.get("ltp") or 0),
                    "pe_ltp": float(pe.get("ltp") or 0),
                    "ce_iv": 0.0,
                    "pe_iv": 0.0,
                    "ce_oi": ce_oi,
                    "pe_oi": pe_oi,
                    "ce_chg_oi": ce_oi - int(ce.get("prevOpenInterest") or ce_oi),
                    "pe_chg_oi": pe_oi - int(pe.get("prevOpenInterest") or pe_oi),
                }

            pcr = round(tot_pe_oi / tot_ce_oi, 2) if tot_ce_oi > 0 else None

            # Compute Max Pain across strikes within +-1500 pts of spot for speed & accuracy
            max_pain = None
            if strikes_map:
                if underlying > 0:
                    near_strikes = sorted(s for s in strikes_map if abs(s - underlying) <= 1500)
                else:
                    near_strikes = sorted(strikes_map.keys())
                min_pain_val = float("inf")
                for test_s in near_strikes:
                    pain = 0.0
                    for s in near_strikes:
                        info = strikes_map[s]
                        if test_s > s:
                            pain += (test_s - s) * info["ce_oi"]
                        elif test_s < s:
                            pain += (s - test_s) * info["pe_oi"]
                    if pain < min_pain_val:
                        min_pain_val = pain
                        max_pain = test_s

            return {
                "source": "Live Groww Option Chain (groww.in)",
                "expiry": expiry_fmt,
                "lot_size": lot_size,
                "underlying": underlying,
                "spot_info": spot_info,
                "pcr": pcr,
                "max_pain": max_pain,
                "highest_call_oi_strike": max_ce_oi[1] if max_ce_oi[0] > 0 else None,
                "highest_put_oi_strike": max_pe_oi[1] if max_pe_oi[0] > 0 else None,
                "atm_iv": None,
                "strikes": strikes_map,
            }
        except Exception as exc:
            logger.debug("Groww option chain fetch failed: %s", exc)
            return None

    async def fetch_option_chain(self, index_name: str) -> Optional[Dict[str, Any]]:
        """Fetch live option chain — Groww primary for NIFTY, NSE fallback."""
        if not self._client:
            return None
        if index_name == "NIFTY":
            groww_oc = await self.fetch_groww_option_chain()
            if groww_oc:
                return groww_oc
        await self._prime_cookies()
        try:
            url = f"https://www.nseindia.com/api/option-chain-indices?symbol={index_name}"
            resp = await self._client.get(url)
            if resp.status_code != 200:
                return None
            payload = resp.json()
            records = payload.get("records", {})
            filtered = payload.get("filtered", {})
            data_rows = filtered.get("data") or records.get("data") or []
            if not data_rows:
                return None

            expiry_dates = records.get("expiryDates") or []
            nearest_expiry = expiry_dates[0] if expiry_dates else next_expiry_date(index_name)[0]
            underlying = float(records.get("underlyingValue") or 0)

            tot_ce_oi = 0
            tot_pe_oi = 0
            max_ce_oi = (-1, 0)
            max_pe_oi = (-1, 0)
            strikes_map: Dict[int, Dict[str, Any]] = {}

            for row in data_rows:
                if row.get("expiryDate") and row.get("expiryDate") != nearest_expiry:
                    continue
                strike = int(row.get("strikePrice", 0))
                ce = row.get("CE") or {}
                pe = row.get("PE") or {}
                ce_oi = int(ce.get("openInterest") or 0)
                pe_oi = int(pe.get("openInterest") or 0)
                tot_ce_oi += ce_oi
                tot_pe_oi += pe_oi
                if ce_oi > max_ce_oi[0]:
                    max_ce_oi = (ce_oi, strike)
                if pe_oi > max_pe_oi[0]:
                    max_pe_oi = (pe_oi, strike)
                strikes_map[strike] = {
                    "ce_ltp": float(ce.get("lastPrice") or 0),
                    "pe_ltp": float(pe.get("lastPrice") or 0),
                    "ce_iv": float(ce.get("impliedVolatility") or 0),
                    "pe_iv": float(pe.get("impliedVolatility") or 0),
                    "ce_oi": ce_oi,
                    "pe_oi": pe_oi,
                    "ce_chg_oi": int(ce.get("changeinOpenInterest") or 0),
                    "pe_chg_oi": int(pe.get("changeinOpenInterest") or 0),
                }

            pcr = round(tot_pe_oi / tot_ce_oi, 2) if tot_ce_oi > 0 else None
            # Approximate Max Pain across strikes near spot
            max_pain = None
            if strikes_map:
                candidate_strikes = sorted(strikes_map.keys())
                min_pain_val = float("inf")
                for test_s in candidate_strikes:
                    pain = 0.0
                    for s, info in strikes_map.items():
                        if test_s > s:
                            pain += (test_s - s) * info["ce_oi"]
                        elif test_s < s:
                            pain += (s - test_s) * info["pe_oi"]
                    if pain < min_pain_val:
                        min_pain_val = pain
                        max_pain = test_s

            atm = round_to_strike(underlying, index_name) if underlying else None
            atm_iv = None
            if atm and atm in strikes_map:
                ivs = [v for v in [strikes_map[atm]["ce_iv"], strikes_map[atm]["pe_iv"]] if v > 0]
                if ivs:
                    atm_iv = round(sum(ivs) / len(ivs), 2)

            return {
                "source": "Live NSE Option Chain",
                "expiry": nearest_expiry,
                "underlying": underlying,
                "pcr": pcr,
                "max_pain": max_pain,
                "highest_call_oi_strike": max_ce_oi[1] if max_ce_oi[0] > 0 else None,
                "highest_put_oi_strike": max_pe_oi[1] if max_pe_oi[0] > 0 else None,
                "atm_iv": atm_iv,
                "strikes": strikes_map,
            }
        except Exception as exc:
            logger.debug("NSE option chain fallback for %s: %s", index_name, exc)
            return None
