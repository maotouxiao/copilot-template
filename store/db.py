"""
Database Store
Handles all PostgreSQL + pgvector operations via Supabase.
Tables: documents, earnings, price_snapshot, user_watchlist, tracked_tickers
"""

import hashlib
import logging
from datetime import datetime
from typing import Any

from sqlalchemy import (
    create_engine,
    text,
    Column,
    String,
    Float,
    Integer,
    DateTime,
    Boolean,
    Text,
)
from sqlalchemy.orm import sessionmaker, declarative_base
from pgvector.sqlalchemy import Vector

from config.settings import SUPABASE_DB_URL, EMBEDDING_DIM

logger = logging.getLogger(__name__)
Base = declarative_base()


# ──────────────────────── ORM Models ────────────────────────


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(EMBEDDING_DIM))
    ticker = Column(String(10), index=True)
    date = Column(String(10), index=True)
    source = Column(String(20))  # finnhub | fmp | edgar
    doc_type = Column(String(30))  # news | financial_statement | filing
    section = Column(String(50))
    title = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Earnings(Base):
    __tablename__ = "earnings"

    ticker = Column(String(10), primary_key=True)
    quarter = Column(String(20), primary_key=True)
    eps = Column(Float)
    revenue = Column(Float)
    net_income = Column(Float)
    guidance = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow)


class PriceSnapshot(Base):
    __tablename__ = "price_snapshot"

    ticker = Column(String(10), primary_key=True)
    date = Column(String(10), primary_key=True)
    close_price = Column(Float)
    pe_ratio = Column(Float)
    market_cap = Column(Float)


class TrackedTicker(Base):
    __tablename__ = "tracked_tickers"

    ticker = Column(String(10), primary_key=True)
    follower_count = Column(Integer, default=1)
    last_news_fetch = Column(DateTime)
    last_financial_fetch = Column(DateTime)
    last_filing_fetch = Column(DateTime)
    is_active = Column(Boolean, default=True)


# ──────────────────────── Store Class ────────────────────────


class DatabaseStore:
    """
    Unified database operations for both structured and vector data.
    Uses SQLAlchemy + pgvector for PostgreSQL on Supabase.
    """

    def __init__(self, db_url: str | None = None):
        self.engine = create_engine(db_url or SUPABASE_DB_URL)
        self.Session = sessionmaker(bind=self.engine)

    def init_tables(self):
        """Create all tables if they don't exist."""
        Base.metadata.create_all(self.engine)
        # Enable pgvector extension
        with self.engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()

    # ─── Document Operations ────────────────────────────────

    def upsert_document(
        self, content: str, embedding: list[float], metadata: dict
    ) -> str:
        """
        Insert or update a document with its embedding.

        Args:
            content: Text content of the chunk
            embedding: 384-dim vector
            metadata: Dict with ticker, date, source, doc_type, section, title

        Returns:
            Document ID
        """
        doc_id = self._generate_id(content, metadata)

        with self.Session() as session:
            existing = session.get(Document, doc_id)
            if existing:
                existing.content = content
                existing.embedding = embedding
                existing.updated_at = datetime.utcnow()
            else:
                doc = Document(
                    id=doc_id,
                    content=content,
                    embedding=embedding,
                    ticker=metadata.get("ticker"),
                    date=metadata.get("date"),
                    source=metadata.get("source"),
                    doc_type=metadata.get("doc_type"),
                    section=metadata.get("section"),
                    title=metadata.get("title"),
                )
                session.add(doc)
            session.commit()

        return doc_id

    def semantic_search(
        self,
        query_embedding: list[float],
        ticker: str | None = None,
        doc_type: str | None = None,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Vector similarity search on documents table using pgvector.

        Args:
            query_embedding: 384-dim query vector
            ticker: Optional filter by ticker
            doc_type: Optional filter by doc_type
            top_k: Number of results

        Returns:
            List of dicts: [{"content", "ticker", "date", "source", "score"}]
        """
        filters = []
        params: dict[str, Any] = {"embedding": str(query_embedding), "top_k": top_k}

        if ticker:
            filters.append("ticker = :ticker")
            params["ticker"] = ticker
        if doc_type:
            filters.append("doc_type = :doc_type")
            params["doc_type"] = doc_type

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

        query = text(f"""
            SELECT content, ticker, date, source, doc_type, title,
                   1 - (embedding <=> :embedding::vector) AS score
            FROM documents
            {where_clause}
            ORDER BY embedding <=> :embedding::vector
            LIMIT :top_k
        """)

        with self.engine.connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [
            {
                "content": row.content,
                "ticker": row.ticker,
                "date": row.date,
                "source": row.source,
                "doc_type": row.doc_type,
                "title": row.title,
                "score": float(row.score),
            }
            for row in rows
        ]

    # ─── Earnings Operations ────────────────────────────────

    def upsert_earnings(self, ticker: str, quarter: str, data: dict):
        """Insert or update earnings data."""
        with self.Session() as session:
            existing = session.get(Earnings, (ticker, quarter))
            if existing:
                existing.eps = data.get("eps")
                existing.revenue = data.get("revenue")
                existing.net_income = data.get("net_income")
                existing.guidance = data.get("guidance")
                existing.updated_at = datetime.utcnow()
            else:
                earning = Earnings(
                    ticker=ticker,
                    quarter=quarter,
                    eps=data.get("eps"),
                    revenue=data.get("revenue"),
                    net_income=data.get("net_income"),
                    guidance=data.get("guidance"),
                )
                session.add(earning)
            session.commit()

    def get_earnings(self, ticker: str, limit: int = 4) -> list[dict]:
        """Get recent earnings for a ticker."""
        with self.Session() as session:
            rows = (
                session.query(Earnings)
                .filter(Earnings.ticker == ticker)
                .order_by(Earnings.quarter.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "ticker": r.ticker,
                    "quarter": r.quarter,
                    "eps": r.eps,
                    "revenue": r.revenue,
                    "net_income": r.net_income,
                    "guidance": r.guidance,
                }
                for r in rows
            ]

    # ─── Watchlist Operations ───────────────────────────────

    def add_to_watchlist(self, user_id: str, ticker: str):
        """Add a ticker to user's watchlist and update tracked_tickers."""
        with self.engine.connect() as conn:
            # Insert into user_watchlist
            conn.execute(
                text("""
                    INSERT INTO user_watchlist (user_id, ticker, added_at)
                    VALUES (:user_id, :ticker, NOW())
                    ON CONFLICT (user_id, ticker) DO NOTHING
                """),
                {"user_id": user_id, "ticker": ticker},
            )
            # Upsert tracked_tickers
            conn.execute(
                text("""
                    INSERT INTO tracked_tickers (ticker, follower_count, is_active)
                    VALUES (:ticker, 1, TRUE)
                    ON CONFLICT (ticker) DO UPDATE
                    SET follower_count = tracked_tickers.follower_count + 1,
                        is_active = TRUE
                """),
                {"ticker": ticker},
            )
            conn.commit()

    def remove_from_watchlist(self, user_id: str, ticker: str):
        """Remove a ticker from user's watchlist."""
        with self.engine.connect() as conn:
            conn.execute(
                text("""
                    DELETE FROM user_watchlist
                    WHERE user_id = :user_id AND ticker = :ticker
                """),
                {"user_id": user_id, "ticker": ticker},
            )
            conn.execute(
                text("""
                    UPDATE tracked_tickers
                    SET follower_count = GREATEST(follower_count - 1, 0)
                    WHERE ticker = :ticker
                """),
                {"ticker": ticker},
            )
            conn.commit()

    def get_watchlist(self, user_id: str) -> list[str]:
        """Get all tickers in a user's watchlist."""
        with self.engine.connect() as conn:
            rows = conn.execute(
                text("SELECT ticker FROM user_watchlist WHERE user_id = :uid ORDER BY added_at"),
                {"uid": user_id},
            ).fetchall()
            return [row.ticker for row in rows]

    def get_active_tickers(self) -> list[str]:
        """Get all tickers that have at least one follower."""
        with self.engine.connect() as conn:
            rows = conn.execute(
                text("""
                    SELECT ticker FROM tracked_tickers
                    WHERE is_active = TRUE AND follower_count > 0
                """)
            ).fetchall()
            return [row.ticker for row in rows]

    # ─── Helpers ────────────────────────────────────────────

    @staticmethod
    def _generate_id(content: str, metadata: dict) -> str:
        """Generate deterministic ID from content + metadata."""
        key = f"{metadata.get('ticker', '')}:{metadata.get('date', '')}:{content[:100]}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]
