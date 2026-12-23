"""NIFTY 50 constituent list, global/commodity macro tickers & NSE NIFTY option parameters."""

from typing import Dict, List

NIFTY50_STOCKS: List[Dict[str, str]] = [
    {"symbol": "ADANIENT", "name": "Adani Enterprises", "sector": "Conglomerate"},
    {"symbol": "ADANIPORTS", "name": "Adani Ports & SEZ", "sector": "Infrastructure"},
    {"symbol": "APOLLOHOSP", "name": "Apollo Hospitals", "sector": "Healthcare"},
    {"symbol": "ASIANPAINT", "name": "Asian Paints", "sector": "Consumer"},
    {"symbol": "AXISBANK", "name": "Axis Bank", "sector": "Banking"},
    {"symbol": "BAJAJ-AUTO", "name": "Bajaj Auto", "sector": "Auto"},
    {"symbol": "BAJFINANCE", "name": "Bajaj Finance", "sector": "NBFC"},
    {"symbol": "BAJAJFINSV", "name": "Bajaj Finserv", "sector": "NBFC"},
    {"symbol": "BEL", "name": "Bharat Electronics", "sector": "Defence"},
    {"symbol": "BHARTIARTL", "name": "Bharti Airtel", "sector": "Telecom"},
    {"symbol": "CIPLA", "name": "Cipla", "sector": "Pharma"},
    {"symbol": "COALINDIA", "name": "Coal India", "sector": "Metals & Mining"},
    {"symbol": "DRREDDY", "name": "Dr. Reddy's Labs", "sector": "Pharma"},
    {"symbol": "EICHERMOT", "name": "Eicher Motors", "sector": "Auto"},
    {"symbol": "ETERNAL", "name": "Eternal (Zomato)", "sector": "Consumer Tech"},
    {"symbol": "GRASIM", "name": "Grasim Industries", "sector": "Cement & Materials"},
    {"symbol": "HCLTECH", "name": "HCL Technologies", "sector": "IT"},
    {"symbol": "HDFCBANK", "name": "HDFC Bank", "sector": "Banking"},
    {"symbol": "HDFCLIFE", "name": "HDFC Life Insurance", "sector": "Insurance"},
    {"symbol": "HEROMOTOCO", "name": "Hero MotoCorp", "sector": "Auto"},
    {"symbol": "HINDALCO", "name": "Hindalco Industries", "sector": "Metals & Mining"},
    {"symbol": "HINDUNILVR", "name": "Hindustan Unilever", "sector": "FMCG"},
    {"symbol": "ICICIBANK", "name": "ICICI Bank", "sector": "Banking"},
    {"symbol": "INDUSINDBK", "name": "IndusInd Bank", "sector": "Banking"},
    {"symbol": "INFY", "name": "Infosys", "sector": "IT"},
    {"symbol": "ITC", "name": "ITC", "sector": "FMCG"},
    {"symbol": "JIOFIN", "name": "Jio Financial Services", "sector": "NBFC"},
    {"symbol": "JSWSTEEL", "name": "JSW Steel", "sector": "Metals & Mining"},
    {"symbol": "KOTAKBANK", "name": "Kotak Mahindra Bank", "sector": "Banking"},
    {"symbol": "LT", "name": "Larsen & Toubro", "sector": "Infrastructure"},
    {"symbol": "M&M", "name": "Mahindra & Mahindra", "sector": "Auto"},
    {"symbol": "MARUTI", "name": "Maruti Suzuki", "sector": "Auto"},
    {"symbol": "NESTLEIND", "name": "Nestle India", "sector": "FMCG"},
    {"symbol": "NTPC", "name": "NTPC", "sector": "Power"},
    {"symbol": "ONGC", "name": "ONGC", "sector": "Oil & Gas"},
    {"symbol": "POWERGRID", "name": "Power Grid Corp", "sector": "Power"},
    {"symbol": "RELIANCE", "name": "Reliance Industries", "sector": "Energy & Telecom"},
    {"symbol": "SBILIFE", "name": "SBI Life Insurance", "sector": "Insurance"},
    {"symbol": "SHRIRAMFIN", "name": "Shriram Finance", "sector": "NBFC"},
    {"symbol": "SBIN", "name": "State Bank of India", "sector": "Banking"},
    {"symbol": "SUNPHARMA", "name": "Sun Pharma", "sector": "Pharma"},
    {"symbol": "TCS", "name": "Tata Consultancy Services", "sector": "IT"},
    {"symbol": "TATACONSUM", "name": "Tata Consumer Products", "sector": "FMCG"},
    {"symbol": "TATAMOTORS", "name": "Tata Motors", "sector": "Auto"},
    {"symbol": "TATASTEEL", "name": "Tata Steel", "sector": "Metals & Mining"},
    {"symbol": "TECHM", "name": "Tech Mahindra", "sector": "IT"},
    {"symbol": "TITAN", "name": "Titan Company", "sector": "Consumer"},
    {"symbol": "TRENT", "name": "Trent", "sector": "Retail"},
    {"symbol": "ULTRACEMCO", "name": "UltraTech Cement", "sector": "Cement & Materials"},
    {"symbol": "WIPRO", "name": "Wipro", "sector": "IT"},
]

YF_SYMBOL_MAP: Dict[str, str] = {"ETERNAL": "ETERNAL.NS"}


def to_yf_symbol(nse_symbol: str) -> str:
    return YF_SYMBOL_MAP.get(nse_symbol, f"{nse_symbol}.NS")


GLOBAL_TICKERS: Dict[str, Dict[str, str]] = {
    "^GSPC": {"name": "S&P 500", "region": "US", "impact_sectors": "IT, Broad Market"},
    "^IXIC": {"name": "Nasdaq Composite", "region": "US", "impact_sectors": "IT, Tech"},
    "^DJI": {"name": "Dow Jones", "region": "US", "impact_sectors": "Industrials, Banking"},
    "^N225": {"name": "Nikkei 225", "region": "Asia", "impact_sectors": "Asian Risk Sentiment"},
    "^HSI": {"name": "Hang Seng", "region": "Asia", "impact_sectors": "Metals & EM Flows"},
    "^TNX": {"name": "US 10Y Yield", "region": "US Macro", "impact_sectors": "Banking, IT, FII Flows"},
    "DX-Y.NYB": {"name": "US Dollar Index (DXY)", "region": "FX", "impact_sectors": "IT, Pharma, FII Flows"},
    "INR=X": {"name": "USD / INR", "region": "FX", "impact_sectors": "IT, Pharma, Oil & Gas"},
    "^INDIAVIX": {"name": "India VIX", "region": "India Volatility", "impact_sectors": "NIFTY Option Premiums"},
}

COMMODITY_TICKERS: Dict[str, Dict[str, str]] = {
    "GC=F": {"name": "Gold Futures (COMEX)", "unit": "USD/oz", "category": "gold"},
    "BZ=F": {"name": "Brent Crude Oil", "unit": "USD/bbl", "category": "crude"},
    "CL=F": {"name": "WTI Crude Oil", "unit": "USD/bbl", "category": "crude"},
}

SECTOR_STOCKS: Dict[str, List[str]] = {
    "IT": ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM"],
    "Banking": ["HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "INDUSINDBK"],
    "Oil & Gas": ["RELIANCE", "ONGC"],
    "Crude Sensitive": ["ASIANPAINT", "GRASIM", "ULTRACEMCO", "MARUTI", "TATAMOTORS"],
    "Gold Sensitive": ["TITAN", "BAJFINANCE", "HDFCBANK"],
    "Pharma": ["SUNPHARMA", "CIPLA", "DRREDDY"],
    "Metals & Mining": ["TATASTEEL", "JSWSTEEL", "HINDALCO", "COALINDIA"],
    "Auto": ["M&M", "MARUTI", "TATAMOTORS", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO"],
}

LOT_SIZES: Dict[str, int] = {"NIFTY": 65}
STRIKE_STEPS: Dict[str, int] = {"NIFTY": 50}
