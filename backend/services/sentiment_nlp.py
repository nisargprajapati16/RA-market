"""Domain-tuned Indian equity, banking, macro & commodity sentiment and catalyst classifier."""

import re
from typing import Dict, List, Tuple
from backend.models import Sentiment

# Weighted positive financial phrases (phrase -> weight)
POSITIVE_PHRASES: Dict[str, float] = {
    # Orders / Contracts / Growth
    "bags order": 2.4,
    "wins order": 2.4,
    "secures order": 2.4,
    "order win": 2.3,
    "order book": 1.6,
    "mega order": 2.6,
    "bulk order": 2.5,
    "large order": 2.3,
    "major order": 2.3,
    "l1 bidder": 2.3,
    "lowest bidder": 2.2,
    "letter of award": 2.2,
    "letter of intent": 2.0,
    "bags contract": 2.3,
    "wins contract": 2.3,
    "secures contract": 2.3,
    "signs mou": 1.8,
    "strategic partnership": 1.6,
    "joint venture": 1.5,
    "expansion plan": 1.5,
    "capex": 1.1,
    "new plant": 1.5,
    "launches": 1.0,
    # Earnings / Quarterly Results
    "beats estimates": 2.5,
    "beat estimates": 2.5,
    "above estimates": 2.3,
    "strong q": 2.0,
    "strong quarter": 2.2,
    "profit jumps": 2.4,
    "profit surges": 2.5,
    "profit rises": 2.0,
    "pat jumps": 2.4,
    "pat rises": 2.0,
    "pat grows": 2.0,
    "net profit up": 2.2,
    "revenue rises": 1.8,
    "revenue jumps": 2.1,
    "margin expansion": 2.2,
    "margins expand": 2.2,
    "ebitda rises": 2.0,
    "raises guidance": 2.4,
    "strong earnings": 2.3,
    "record profit": 2.5,
    "record revenue": 2.3,
    "double-digit growth": 2.0,
    "credit growth": 1.8,
    "deposit growth": 1.5,
    "nii rises": 2.0,
    "nii jumps": 2.2,
    "nim improves": 2.1,
    "asset quality improves": 2.2,
    "gnpa falls": 2.2,
    "gnpa declines": 2.2,
    "npa improves": 2.0,
    # Corporate / Analyst / Market Actions
    "upgrades": 2.1,
    "upgrade": 1.9,
    "buy rating": 2.0,
    "outperform": 1.9,
    "overweight": 1.8,
    "raises target": 2.1,
    "target price raised": 2.2,
    "hikes target": 2.1,
    "usfda approval": 2.5,
    "fda approval": 2.4,
    "nod from rbi": 2.0,
    "rbi approves": 2.0,
    "rbi lifts": 2.4,
    "sebi approves": 1.7,
    "dividend": 1.2,
    "buyback": 2.1,
    "bonus issue": 1.9,
    "stock split": 1.6,
    "bulk deal buy": 2.0,
    "block deal": 0.6,
    "promoters increase stake": 2.2,
    "fii buying": 1.8,
    "dii buying": 1.6,
    "rally": 1.6,
    "surges": 1.8,
    "jumps": 1.6,
    "rises": 1.2,
    "gains": 1.3,
    "bullish": 1.8,
    "breakout": 1.9,
    "52-week high": 1.8,
    "all-time high": 1.9,
    "record high": 1.8,
    "rate cut": 1.8,
    "stimulus": 1.7,
    "easing inflation": 1.8,
    "strong demand": 1.7,
    "robust": 1.4,
    "optimistic": 1.3,
    "positive": 1.2,
}

# Weighted negative financial phrases
NEGATIVE_PHRASES: Dict[str, float] = {
    # Earnings misses / Weak results
    "misses estimates": 2.6,
    "miss estimates": 2.6,
    "below estimates": 2.4,
    "profit falls": 2.4,
    "profit drops": 2.4,
    "profit plunges": 2.7,
    "profit slumps": 2.6,
    "profit declines": 2.2,
    "pat falls": 2.4,
    "pat drops": 2.4,
    "net loss": 2.7,
    "posts loss": 2.6,
    "revenue falls": 2.1,
    "revenue declines": 2.0,
    "margin pressure": 2.1,
    "margins shrink": 2.2,
    "margin contraction": 2.2,
    "cuts guidance": 2.5,
    "lowers guidance": 2.5,
    "weak quarter": 2.2,
    "weak earnings": 2.3,
    "disappointing": 2.0,
    "slippages rise": 2.4,
    "gnpa rises": 2.4,
    "npa rises": 2.3,
    "nim shrinks": 2.2,
    "nim contracts": 2.2,
    "provisioning jumps": 2.2,
    "bad loans": 2.1,
    # Regulatory / Corporate Shock / Major Negative Changes
    "rbi penalty": 2.4,
    "rbi bans": 2.8,
    "rbi bars": 2.8,
    "rbi restricts": 2.7,
    "sebi bans": 2.7,
    "sebi penalty": 2.3,
    "usfda warning": 2.7,
    "fda warning": 2.6,
    "form 483": 2.3,
    "observations": 1.5,
    "import alert": 2.6,
    "ceo resigns": 2.5,
    "md resigns": 2.4,
    "cfo resigns": 2.3,
    "resignation": 1.8,
    "fraud": 3.0,
    "scam": 3.0,
    "probe": 2.2,
    "investigation": 2.0,
    "raid": 2.2,
    "ed raid": 2.6,
    "tax demand": 1.9,
    "gst notice": 1.6,
    "show cause": 1.9,
    "default": 2.6,
    "insolvency": 2.8,
    "downgrades": 2.2,
    "downgrade": 2.1,
    "sell rating": 2.1,
    "underperform": 2.0,
    "underweight": 1.9,
    "cuts target": 2.1,
    "slashes target": 2.3,
    "promoter pledge": 2.0,
    "promoter sells": 1.9,
    "stake sale": 1.3,
    "order cancelled": 2.6,
    "contract terminated": 2.6,
    "layoffs": 1.8,
    "plant shutdown": 2.2,
    "fire at": 2.0,
    "strike": 1.6,
    # Market / Macro weakness
    "sell-off": 2.2,
    "selloff": 2.2,
    "plunges": 2.2,
    "crashes": 2.4,
    "tumbles": 2.1,
    "slumps": 2.0,
    "falls": 1.4,
    "drops": 1.4,
    "declines": 1.3,
    "slides": 1.6,
    "sinks": 2.0,
    "bearish": 1.8,
    "breakdown": 1.9,
    "52-week low": 1.9,
    "tariff": 1.6,
    "tariffs": 1.6,
    "trade war": 2.1,
    "rate hike": 2.0,
    "hawkish": 1.8,
    "inflation surges": 2.0,
    "recession": 2.2,
    "geopolitical": 1.5,
    "war escalat": 2.2,
    "fii selling": 1.9,
    "outflows": 1.7,
}

# Pillar classification keywords
BULK_ORDER_KEYWORDS = [
    "order", "contract", "tender", "l1 bidder", "lowest bidder", "letter of award",
    "loa", "loi", "mou", "bagged", "bags", "secures", "wins deal", "deal win",
    "order book", "bulk deal", "block deal", "capex", "mandate", "project win",
    "tie-up", "partnership", "consortium", "loan book", "credit disbursement",
    "institutional", "co-lending",
]

MAJOR_CHANGE_KEYWORDS = [
    "merger", "acquisition", "acquires", "demerger", "buyback", "split", "bonus",
    "ceo", "md ", "cfo", "chairman", "resign", "appoint", "board approves",
    "fundraise", "qip", "rights issue", "stake sale", "promoter", "rbi", "sebi",
    "usfda", "fda", "penalty", "ban", "restrict", "upgrade", "downgrade",
    "rating", "restructuring", "divest", "subsidiary", "ipo", "listing",
    "tax demand", "investigation", "probe", "approval", "nod", "launch",
]

QUARTERLY_RESULT_KEYWORDS = [
    "q1", "q2", "q3", "q4", "quarter", "quarterly", "results", "earnings",
    "net profit", "pat ", "revenue", "ebitda", "margin", "guidance", "estimates",
    "nii", "nim", "gnpa", "nnpa", "npa", "slippages", "provisions", "deposit",
    "advances", "business update", "pre-quarterly", "fy25", "fy26", "fy27",
    "yoy", "qoq", "sales volume", "dispatches", "brokerage preview",
]


def score_text(text: str) -> Tuple[float, Sentiment, List[str]]:
    """Return (score in [-10, +10], sentiment, matched_tags) for a financial headline."""
    lower = f" {text.lower()} "
    pos = 0.0
    neg = 0.0

    for phrase, weight in POSITIVE_PHRASES.items():
        if phrase in lower:
            pos += weight

    for phrase, weight in NEGATIVE_PHRASES.items():
        if phrase in lower:
            neg += weight

    # Detect percentage moves mentioned directly in headlines (e.g., "jumps 14%", "down 5%")
    pct_match = re.findall(r"(\d+(?:\.\d+)?)\s*%", lower)
    if pct_match and (pos > 0 or neg > 0):
        max_pct = max(float(x) for x in pct_match[:3])
        boost = min(max_pct / 20.0, 1.0)
        if pos > neg:
            pos += boost
        elif neg > pos:
            neg += boost

    net = max(-10.0, min(10.0, pos - neg))
    if net >= 0.9:
        sentiment: Sentiment = "Positive"
    elif net <= -0.9:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"

    tags: List[str] = []
    if any(k in lower for k in BULK_ORDER_KEYWORDS):
        tags.append("Bulk/Order")
    if any(k in lower for k in MAJOR_CHANGE_KEYWORDS):
        tags.append("Major Change")
    if any(k in lower for k in QUARTERLY_RESULT_KEYWORDS):
        tags.append("Quarterly Results")

    return round(net, 2), sentiment, tags


def sentiment_from_score(score: float, pos_thresh: float = 15.0, neg_thresh: float = -15.0) -> Sentiment:
    if score >= pos_thresh:
        return "Positive"
    if score <= neg_thresh:
        return "Negative"
    return "Neutral"
