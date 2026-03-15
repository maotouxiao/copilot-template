"""
Ingestion Pipeline
Orchestrates: fetch → clean → chunk → embed → store
Runs as a background job (GitHub Actions cron) or manually.
"""

import logging
from datetime import datetime

from ingestion.fetchers.finnhub_client import FinnhubClient
from ingestion.fetchers.fmp_client import FMPClient
from ingestion.fetchers.edgar_client import EdgarClient
from ingestion.cleaner import clean_news_article, clean_financial_statement
from ingestion.chunker import chunk_with_metadata
from embedder.embedding import Embedder
from store.db import DatabaseStore

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """
    Main ingestion pipeline.
    Fetches data from all sources, cleans, chunks, embeds, and stores.
    """

    def __init__(self):
        self.finnhub = FinnhubClient()
        self.fmp = FMPClient()
        self.edgar = EdgarClient()
        self.embedder = Embedder()
        self.db = DatabaseStore()

    def run_full_ingest(self, tickers: list[str]) -> dict:
        """
        Run full ingestion for a list of tickers.
        Called by scheduled GitHub Actions job.

        Args:
            tickers: List of stock symbols to ingest

        Returns:
            Summary dict: {"news": N, "financials": N, "filings": N, "errors": [...]}
        """
        summary = {"news": 0, "financials": 0, "filings": 0, "errors": []}

        for ticker in tickers:
            logger.info(f"Ingesting data for {ticker}...")
            try:
                summary["news"] += self._ingest_news(ticker)
            except Exception as e:
                summary["errors"].append(f"{ticker}/news: {e}")
                logger.error(f"Failed to ingest news for {ticker}: {e}")

            try:
                summary["financials"] += self._ingest_financials(ticker)
            except Exception as e:
                summary["errors"].append(f"{ticker}/financials: {e}")
                logger.error(f"Failed to ingest financials for {ticker}: {e}")

            # TODO: Add filing ingestion once EdgarClient is complete
            # try:
            #     summary["filings"] += self._ingest_filings(ticker)
            # except Exception as e:
            #     summary["errors"].append(f"{ticker}/filings: {e}")

        logger.info(f"Ingestion complete: {summary}")
        return summary

    def _ingest_news(self, ticker: str) -> int:
        """Fetch, clean, chunk, embed, and store news for a ticker."""
        articles = self.finnhub.get_company_news(ticker, days_back=1)
        count = 0

        for article in articles:
            text = clean_news_article(article)
            if not text:
                continue

            chunks = chunk_with_metadata(
                text=text,
                metadata={
                    "ticker": ticker,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "source": "finnhub",
                    "doc_type": "news",
                    "title": article.get("headline", ""),
                },
            )

            for chunk in chunks:
                embedding = self.embedder.encode_query(chunk["content"])
                self.db.upsert_document(
                    content=chunk["content"],
                    embedding=embedding,
                    metadata=chunk["metadata"],
                )
                count += 1

        return count

    def _ingest_financials(self, ticker: str) -> int:
        """Fetch, clean, embed, and store financial statements."""
        count = 0

        # Income statements
        statements = self.fmp.get_income_statement(ticker, period="quarter", limit=2)
        for stmt in statements:
            text = clean_financial_statement(stmt, "income_statement")
            embedding = self.embedder.encode_query(text)
            self.db.upsert_document(
                content=text,
                embedding=embedding,
                metadata={
                    "ticker": ticker,
                    "date": stmt.get("date", ""),
                    "source": "fmp",
                    "doc_type": "financial_statement",
                    "section": "income_statement",
                    "title": f"Income Statement {stmt.get('period', '')} {stmt.get('date', '')}",
                },
            )
            count += 1

            # Also store structured earnings data
            self.db.upsert_earnings(
                ticker=ticker,
                quarter=f"{stmt.get('period', 'FY')} {stmt.get('calendarYear', '')}",
                data={
                    "eps": stmt.get("eps"),
                    "revenue": stmt.get("revenue"),
                    "net_income": stmt.get("netIncome"),
                    "guidance": None,  # Not available from FMP
                },
            )

        return count

    def _ingest_filings(self, ticker: str) -> int:
        """Fetch, clean, chunk, embed, and store SEC filings."""
        # TODO: Implement once EdgarClient.search_filings is complete
        raise NotImplementedError("Filing ingestion not yet implemented")

    def run_initial_ingest(self, ticker: str) -> dict:
        """
        Run initial deep ingestion for a newly-added ticker.
        Fetches more historical data than the regular scheduled run.

        Args:
            ticker: Stock symbol

        Returns:
            Summary dict
        """
        logger.info(f"Running initial deep ingest for {ticker}")
        summary = {"news": 0, "financials": 0, "filings": 0, "errors": []}

        # More history for initial ingest
        try:
            articles = self.finnhub.get_company_news(ticker, days_back=30)
            # ... process similar to _ingest_news but with more data
            summary["news"] = len(articles)
        except Exception as e:
            summary["errors"].append(str(e))

        try:
            summary["financials"] += self._ingest_financials(ticker)
        except Exception as e:
            summary["errors"].append(str(e))

        return summary
