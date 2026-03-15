"""
Finnhub API Client
Fetches: company news, earnings surprises, basic financials.
API Docs: https://finnhub.io/docs/api
Rate Limit: 60 requests/minute (free tier)
"""

import finnhub
from datetime import datetime, timedelta
from config.settings import FINNHUB_API_KEY


class FinnhubClient:
    """Wrapper around finnhub-python SDK."""

    def __init__(self):
        self.client = finnhub.Client(api_key=FINNHUB_API_KEY)

    def get_company_news(
        self, ticker: str, days_back: int = 7
    ) -> list[dict]:
        """
        Fetch recent news for a ticker.

        Args:
            ticker: Stock symbol (e.g. "AAPL")
            days_back: Number of days to look back

        Returns:
            List of news dicts with keys:
            [headline, summary, source, url, datetime, related]
        """
        today = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
        news = self.client.company_news(ticker, _from=start, to=today)
        return news

    def get_earnings_surprises(self, ticker: str, limit: int = 4) -> list[dict]:
        """
        Fetch recent earnings surprises.

        Args:
            ticker: Stock symbol
            limit: Number of quarters

        Returns:
            List of dicts with keys:
            [actual, estimate, period, quarter, surprise, surprisePercent, symbol, year]
        """
        surprises = self.client.company_earnings(ticker, limit=limit)
        return surprises

    def get_basic_financials(self, ticker: str) -> dict:
        """
        Fetch key financial metrics (PE, market cap, 52w high/low, etc.)

        Args:
            ticker: Stock symbol

        Returns:
            Dict with 'metric' key containing financial data
        """
        data = self.client.company_basic_financials(ticker, "all")
        return data.get("metric", {})

    def get_company_profile(self, ticker: str) -> dict:
        """
        Fetch company profile info (name, sector, market cap, etc.)

        Args:
            ticker: Stock symbol

        Returns:
            Dict with company profile fields
        """
        return self.client.company_profile2(symbol=ticker)
