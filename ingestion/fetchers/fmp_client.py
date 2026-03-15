"""
Financial Modeling Prep (FMP) Client
Fetches: income statements, balance sheets, cash flow statements.
API Docs: https://site.financialmodelingprep.com/developer/docs
Rate Limit: 250 requests/day (free tier)
"""

import requests
from config.settings import FMP_API_KEY


class FMPClient:
    """Wrapper for Financial Modeling Prep API."""

    BASE_URL = "https://financialmodelingprep.com/api/v3"

    def __init__(self):
        self.api_key = FMP_API_KEY

    def _get(self, endpoint: str, params: dict | None = None) -> list | dict:
        """Base GET request helper."""
        params = params or {}
        params["apikey"] = self.api_key
        url = f"{self.BASE_URL}/{endpoint}"
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def get_income_statement(
        self, ticker: str, period: str = "annual", limit: int = 4
    ) -> list[dict]:
        """
        Fetch income statements.

        Args:
            ticker: Stock symbol
            period: "annual" or "quarter"
            limit: Number of periods

        Returns:
            List of income statement dicts with keys like:
            [revenue, netIncome, eps, ebitda, operatingIncome, ...]
        """
        return self._get(
            f"income-statement/{ticker}",
            {"period": period, "limit": limit},
        )

    def get_balance_sheet(
        self, ticker: str, period: str = "annual", limit: int = 4
    ) -> list[dict]:
        """
        Fetch balance sheets.

        Args:
            ticker: Stock symbol
            period: "annual" or "quarter"
            limit: Number of periods

        Returns:
            List of balance sheet dicts with keys like:
            [totalAssets, totalLiabilities, totalEquity, cash, ...]
        """
        return self._get(
            f"balance-sheet-statement/{ticker}",
            {"period": period, "limit": limit},
        )

    def get_cash_flow(
        self, ticker: str, period: str = "annual", limit: int = 4
    ) -> list[dict]:
        """
        Fetch cash flow statements.

        Args:
            ticker: Stock symbol
            period: "annual" or "quarter"
            limit: Number of periods

        Returns:
            List of cash flow dicts with keys like:
            [operatingCashFlow, freeCashFlow, capitalExpenditure, ...]
        """
        return self._get(
            f"cash-flow-statement/{ticker}",
            {"period": period, "limit": limit},
        )

    def get_key_metrics(
        self, ticker: str, period: str = "annual", limit: int = 4
    ) -> list[dict]:
        """
        Fetch key financial metrics (PE, PB, ROE, debt ratios, etc.)

        Args:
            ticker: Stock symbol
            period: "annual" or "quarter"
            limit: Number of periods

        Returns:
            List of metric dicts
        """
        return self._get(
            f"key-metrics/{ticker}",
            {"period": period, "limit": limit},
        )

    def get_quote(self, ticker: str) -> dict:
        """
        Fetch real-time quote for a ticker.

        Returns:
            Dict with price, change, volume, marketCap, pe, etc.
        """
        result = self._get(f"quote/{ticker}")
        return result[0] if result else {}
