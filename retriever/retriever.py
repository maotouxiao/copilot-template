"""
Retriever
Combines vector search + structured SQL queries to build context for LLM.
Supports three retrieval modes: semantic, structured, hybrid.
"""

import logging
from embedder.embedding import Embedder
from store.db import DatabaseStore

logger = logging.getLogger(__name__)


class Retriever:
    """
    Retrieves relevant context for a user query.
    Combines pgvector semantic search with structured SQL lookups.
    """

    def __init__(self):
        self.embedder = Embedder()
        self.db = DatabaseStore()

    def retrieve(
        self,
        query: str,
        ticker: str | None = None,
        mode: str = "hybrid",
        top_k: int = 5,
    ) -> str:
        """
        Retrieve context for a query.

        Args:
            query: User's natural language query
            ticker: Optional ticker filter
            mode: "semantic" | "structured" | "hybrid"
            top_k: Number of vector results

        Returns:
            Combined context string ready for LLM prompt
        """
        context_parts: list[str] = []

        if mode in ("semantic", "hybrid"):
            semantic_ctx = self._semantic_search(query, ticker, top_k)
            if semantic_ctx:
                context_parts.append("### 相关文档\n" + semantic_ctx)

        if mode in ("structured", "hybrid") and ticker:
            structured_ctx = self._structured_lookup(ticker)
            if structured_ctx:
                context_parts.append("### 结构化数据\n" + structured_ctx)

        if not context_parts:
            return "（未找到相关数据）"

        return "\n\n".join(context_parts)

    def _semantic_search(
        self, query: str, ticker: str | None, top_k: int
    ) -> str:
        """Run vector similarity search and format results."""
        query_vec = self.embedder.encode_query(query)
        results = self.db.semantic_search(
            query_embedding=query_vec,
            ticker=ticker,
            top_k=top_k,
        )

        if not results:
            return ""

        blocks = []
        for i, doc in enumerate(results, 1):
            score = doc["score"]
            source = doc.get("source", "unknown")
            title = doc.get("title", "")
            content = doc["content"]
            blocks.append(
                f"[{i}] (相关度: {score:.2f}, 来源: {source}) {title}\n{content}"
            )

        return "\n\n".join(blocks)

    def _structured_lookup(self, ticker: str) -> str:
        """Fetch structured data (earnings, etc.) and format as text."""
        parts = []

        # Earnings data
        earnings = self.db.get_earnings(ticker, limit=4)
        if earnings:
            parts.append(f"**{ticker} 近期财报:**")
            for e in earnings:
                line = f"  {e['quarter']}: EPS={e['eps']}, Revenue={e['revenue']}"
                if e.get("net_income"):
                    line += f", Net Income={e['net_income']}"
                parts.append(line)

        return "\n".join(parts)

    def retrieve_for_tickers(
        self, query: str, tickers: list[str], top_k_per_ticker: int = 3
    ) -> str:
        """
        Retrieve context across multiple tickers.
        Useful for portfolio-level or comparative queries.

        Args:
            query: User query
            tickers: List of tickers
            top_k_per_ticker: Results per ticker

        Returns:
            Combined context string
        """
        all_parts = []
        for ticker in tickers:
            ctx = self.retrieve(query, ticker=ticker, top_k=top_k_per_ticker)
            if ctx and ctx != "（未找到相关数据）":
                all_parts.append(f"## {ticker}\n{ctx}")

        return "\n\n---\n\n".join(all_parts) if all_parts else "（未找到相关数据）"
