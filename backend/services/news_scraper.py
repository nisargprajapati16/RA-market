"""Async Google News RSS & Indian Financial RSS scraper with deduplication and concurrency limits."""

import asyncio
import logging
import re
from typing import Dict, List
from urllib.parse import quote_plus
import feedparser
import httpx

from backend.models import NewsItem
from backend.services.sentiment_nlp import score_text

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}

INDIAN_MARKET_RSS_FEEDS: List[Dict[str, str]] = [
    {"name": "ET Markets", "url": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"},
    {"name": "ET Stocks", "url": "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms"},
    {"name": "Livemint Markets", "url": "https://www.livemint.com/rss/markets"},
    {"name": "Moneycontrol Market", "url": "https://www.moneycontrol.com/rss/marketreports.xml"},
    {"name": "Moneycontrol Business", "url": "https://www.moneycontrol.com/rss/business.xml"},
    {"name": "Business Standard Markets", "url": "https://www.business-standard.com/rss/markets-106.rss"},
]


def _clean_title(raw_title: str) -> str:
    # Strip trailing " - Source Name" common in Google News RSS
    parts = raw_title.rsplit(" - ", 1)
    return parts[0].strip() if len(parts) == 2 and len(parts[1]) < 45 else raw_title.strip()


def _extract_source(raw_title: str, default_source: str = "") -> str:
    parts = raw_title.rsplit(" - ", 1)
    if len(parts) == 2 and len(parts[1]) < 45:
        return parts[1].strip()
    return default_source or "Market Wire"


def _dedupe_news(items: List[NewsItem], limit: int = 8) -> List[NewsItem]:
    seen = set()
    out: List[NewsItem] = []
    for item in items:
        key = re.sub(r"[^a-z0-9]+", "", item.title.lower())[:55]
        if key and key not in seen:
            seen.add(key)
            out.append(item)
        if len(out) >= limit:
            break
    return out


class NewsScraper:
    """Shared async news fetcher for a single analysis run."""

    def __init__(self, concurrency: int = 10) -> None:
        self._sem = asyncio.Semaphore(concurrency)
        self.broad_market_news: List[NewsItem] = []
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "NewsScraper":
        self._client = httpx.AsyncClient(headers=HEADERS, timeout=10.0, follow_redirects=True)
        return self

    async def __aexit__(self, *args) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _fetch_rss(self, url: str, default_source: str = "", limit: int = 12) -> List[NewsItem]:
        if not self._client:
            return []
        async with self._sem:
            try:
                resp = await self._client.get(url)
                if resp.status_code != 200:
                    return []
                parsed = feedparser.parse(resp.text)
                items: List[NewsItem] = []
                for entry in parsed.entries[:limit]:
                    raw_title = getattr(entry, "title", "") or ""
                    if not raw_title:
                        continue
                    title = _clean_title(raw_title)
                    source = _extract_source(raw_title, default_source)
                    published = getattr(entry, "published", "") or ""
                    link = getattr(entry, "link", "") or ""
                    score, sentiment, tags = score_text(title)
                    items.append(
                        NewsItem(
                            title=title,
                            source=source,
                            published=published[:25],
                            link=link,
                            sentiment=sentiment,
                            score=score,
                            tags=tags,
                        )
                    )
                return items
            except Exception as exc:
                logger.debug("RSS fetch failed for %s: %s", url, exc)
                return []

    async def fetch_google_news(self, query: str, when: str = "7d", limit: int = 8) -> List[NewsItem]:
        encoded = quote_plus(f"{query} when:{when}")
        url = f"https://news.google.com/rss/search?q={encoded}&hl=en-IN&gl=IN&ceid=IN:en"
        items = await self._fetch_rss(url, default_source="Google News", limit=limit)
        return _dedupe_news(items, limit=limit)

    async def preload_indian_market_feeds(self) -> List[NewsItem]:
        tasks = [
            self._fetch_rss(feed["url"], default_source=feed["name"], limit=25)
            for feed in INDIAN_MARKET_RSS_FEEDS
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        combined: List[NewsItem] = []
        for res in results:
            if isinstance(res, list):
                combined.extend(res)
        self.broad_market_news = _dedupe_news(combined, limit=160)
        return self.broad_market_news

    def match_broad_news_for_company(self, symbol: str, company_name: str) -> List[NewsItem]:
        """Match preloaded broad Indian RSS headlines to a specific stock."""
        sym_low = symbol.lower().replace("-", " ")
        # Use distinguishing name prefix (e.g. "Reliance", "Infosys", "HDFC Bank")
        short_name = company_name.lower().replace(" industries", "").replace(" company", "").replace(" ltd", "").strip()
        tokens = [t for t in [sym_low, short_name] if len(t) >= 3]
        if symbol == "LT":
            tokens = ["larsen", "l&t"]
        elif symbol == "M&M":
            tokens = ["mahindra & mahindra", "m&m"]
        elif symbol == "SBIN":
            tokens = ["state bank of india", "sbi "]
        elif symbol == "BEL":
            tokens = ["bharat electronics"]
        elif symbol == "ITC":
            tokens = [" itc ", "itc ltd", "itc's"]

        matched: List[NewsItem] = []
        for item in self.broad_market_news:
            hay = f" {item.title.lower()} "
            if any(tok in hay for tok in tokens):
                matched.append(item)
        return matched[:5]
