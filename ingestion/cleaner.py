"""
Text Cleaner
Cleans raw text from various sources (HTML filings, news articles, etc.)
before chunking and embedding.
"""

import re
from bs4 import BeautifulSoup


def clean_html(raw_html: str) -> str:
    """
    Strip HTML tags and extract clean text.

    Args:
        raw_html: Raw HTML string (e.g., from SEC filing)

    Returns:
        Clean plain text
    """
    soup = BeautifulSoup(raw_html, "html.parser")

    # Remove script and style elements
    for tag in soup(["script", "style", "meta", "link"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    return _normalize_whitespace(text)


def clean_news_article(article: dict) -> str:
    """
    Format a news article dict into a clean text block.

    Args:
        article: Dict with keys [headline, summary, source, datetime, related]

    Returns:
        Formatted text block:
        "[Source] Headline\nSummary\nRelated: AAPL, MSFT"
    """
    parts = []
    if article.get("source"):
        parts.append(f"[{article['source']}]")
    if article.get("headline"):
        parts.append(article["headline"])
    text = " ".join(parts)

    if article.get("summary"):
        text += f"\n{article['summary']}"
    if article.get("related"):
        text += f"\nRelated tickers: {article['related']}"
    return text.strip()


def clean_financial_statement(statement: dict, statement_type: str) -> str:
    """
    Convert a financial statement dict into a readable text block.

    Args:
        statement: Dict from FMP API (income/balance/cashflow)
        statement_type: "income_statement" | "balance_sheet" | "cash_flow"

    Returns:
        Formatted text like:
        "Income Statement Q1 2025 (AAPL)
         Revenue: $94.8B | Net Income: $23.6B | EPS: $1.52 ..."
    """
    # Key fields per statement type
    key_fields = {
        "income_statement": [
            "revenue", "netIncome", "eps", "ebitda",
            "operatingIncome", "grossProfit",
        ],
        "balance_sheet": [
            "totalAssets", "totalLiabilities",
            "totalStockholdersEquity", "cashAndCashEquivalents",
            "totalDebt",
        ],
        "cash_flow": [
            "operatingCashFlow", "freeCashFlow",
            "capitalExpenditure", "dividendsPaid",
        ],
    }

    ticker = statement.get("symbol", "N/A")
    date = statement.get("date", "N/A")
    period = statement.get("period", "FY")

    header = f"{statement_type.replace('_', ' ').title()} {period} {date} ({ticker})"
    fields = key_fields.get(statement_type, [])

    lines = [header]
    for field in fields:
        value = statement.get(field)
        if value is not None:
            lines.append(f"  {field}: {_format_number(value)}")

    return "\n".join(lines)


def _normalize_whitespace(text: str) -> str:
    """Collapse multiple whitespace/newlines into single spaces."""
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _format_number(value) -> str:
    """Format large numbers with B/M suffixes."""
    if not isinstance(value, (int, float)):
        return str(value)
    abs_val = abs(value)
    if abs_val >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    elif abs_val >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    elif abs_val >= 1_000:
        return f"${value / 1_000:.2f}K"
    else:
        return f"${value:.2f}"
