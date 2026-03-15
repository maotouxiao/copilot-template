"""
Query Router
Classifies user queries to determine the best retrieval strategy.
Routes to: semantic search, structured SQL, or hybrid.
"""

import re


class QueryRouter:
    """
    Routes user queries to the appropriate retrieval mode.

    Rules:
    - Structured: queries about specific numbers (EPS, revenue, PE ratio)
    - Semantic: open-ended questions, summaries, analysis
    - Hybrid: queries that need both (e.g., "summarize AAPL earnings")
    """

    # Keywords that indicate structured data needs
    STRUCTURED_KEYWORDS = {
        "eps", "revenue", "net income", "profit", "margin",
        "pe ratio", "p/e", "market cap", "price", "earnings",
        "debt", "cash flow", "roi", "roe", "roa",
        "balance sheet", "income statement",
        "营收", "利润", "市盈率", "市值", "每股收益",
        "负债", "现金流", "资产",
    }

    # Keywords that indicate semantic search needs
    SEMANTIC_KEYWORDS = {
        "news", "what happened", "summarize", "explain",
        "why", "how", "outlook", "forecast", "risk",
        "analysis", "opinion", "trend", "sentiment",
        "新闻", "总结", "分析", "为什么", "怎么样",
        "趋势", "风险", "展望",
    }

    def route(self, query: str) -> dict:
        """
        Classify a query and extract metadata.

        Args:
            query: User's natural language query

        Returns:
            Dict with keys:
            - mode: "semantic" | "structured" | "hybrid"
            - tickers: list of detected ticker symbols
            - intent: brief description of detected intent
        """
        query_lower = query.lower()

        # Extract tickers (uppercase 1-5 letter words)
        tickers = self._extract_tickers(query)

        # Score each mode
        structured_score = sum(
            1 for kw in self.STRUCTURED_KEYWORDS if kw in query_lower
        )
        semantic_score = sum(
            1 for kw in self.SEMANTIC_KEYWORDS if kw in query_lower
        )

        # Determine mode
        if structured_score > 0 and semantic_score > 0:
            mode = "hybrid"
        elif structured_score > semantic_score:
            mode = "structured"
        elif semantic_score > 0:
            mode = "semantic"
        else:
            mode = "hybrid"  # Default to hybrid when unclear

        return {
            "mode": mode,
            "tickers": tickers,
            "intent": self._detect_intent(query_lower),
        }

    def _extract_tickers(self, query: str) -> list[str]:
        """Extract stock ticker symbols from query."""
        # Match $AAPL or standalone uppercase 1-5 letter words
        dollar_tickers = re.findall(r"\$([A-Z]{1,5})", query)
        # Also match bare uppercase words that look like tickers
        bare_tickers = re.findall(r"\b([A-Z]{1,5})\b", query)

        # Filter out common English words
        stop_words = {
            "I", "A", "THE", "AND", "OR", "IS", "IT", "TO", "IN",
            "FOR", "OF", "ON", "AT", "BY", "WITH", "NOT", "BUT",
            "ALL", "ARE", "WAS", "BE", "HAS", "HAD", "DO", "IF",
            "EPS", "PE", "ROE", "ROA", "ETF", "IPO", "CEO", "CFO",
        }

        all_tickers = set(dollar_tickers) | set(bare_tickers)
        return [t for t in all_tickers if t not in stop_words]

    def _detect_intent(self, query_lower: str) -> str:
        """Simple intent detection."""
        if any(w in query_lower for w in ["compare", "vs", "对比", "比较"]):
            return "comparison"
        if any(w in query_lower for w in ["news", "新闻", "what happened", "发生了什么"]):
            return "news_summary"
        if any(w in query_lower for w in ["earnings", "财报", "revenue", "营收"]):
            return "earnings_analysis"
        if any(w in query_lower for w in ["suggest", "recommend", "建议", "推荐"]):
            return "trade_suggestion"
        if any(w in query_lower for w in ["digest", "daily", "简报", "今日"]):
            return "daily_digest"
        return "general_analysis"
