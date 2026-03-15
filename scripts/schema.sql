-- QuantAgent Database Schema
-- PostgreSQL + pgvector on Supabase
-- Run this in Supabase SQL Editor to initialize the database.

-- ============================================================
-- 1. Enable pgvector extension
-- ============================================================
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================================
-- 2. Documents table (vector search target)
-- ============================================================
CREATE TABLE IF NOT EXISTS documents (
    id          TEXT PRIMARY KEY,
    content     TEXT NOT NULL,
    embedding   VECTOR(384),          -- all-MiniLM-L6-v2 output dimension
    ticker      VARCHAR(10),
    date        VARCHAR(10),          -- YYYY-MM-DD
    source      VARCHAR(20),          -- finnhub | fmp | edgar
    doc_type    VARCHAR(30),          -- news | financial_statement | filing
    section     VARCHAR(50),          -- income_statement | balance_sheet | etc.
    title       TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- HNSW index for fast approximate nearest neighbor search
CREATE INDEX IF NOT EXISTS idx_documents_embedding
    ON documents
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- Filtering indexes
CREATE INDEX IF NOT EXISTS idx_documents_ticker ON documents (ticker);
CREATE INDEX IF NOT EXISTS idx_documents_date ON documents (date);
CREATE INDEX IF NOT EXISTS idx_documents_doc_type ON documents (doc_type);
CREATE INDEX IF NOT EXISTS idx_documents_ticker_date ON documents (ticker, date);

-- ============================================================
-- 3. Earnings table (structured data)
-- ============================================================
CREATE TABLE IF NOT EXISTS earnings (
    ticker      VARCHAR(10) NOT NULL,
    quarter     VARCHAR(20) NOT NULL,  -- e.g. "Q1 2025"
    eps         DOUBLE PRECISION,
    revenue     DOUBLE PRECISION,
    net_income  DOUBLE PRECISION,
    guidance    TEXT,
    updated_at  TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (ticker, quarter)
);

CREATE INDEX IF NOT EXISTS idx_earnings_ticker ON earnings (ticker);

-- ============================================================
-- 4. Price snapshot table
-- ============================================================
CREATE TABLE IF NOT EXISTS price_snapshot (
    ticker      VARCHAR(10) NOT NULL,
    date        VARCHAR(10) NOT NULL,  -- YYYY-MM-DD
    close_price DOUBLE PRECISION,
    pe_ratio    DOUBLE PRECISION,
    market_cap  DOUBLE PRECISION,
    PRIMARY KEY (ticker, date)
);

-- ============================================================
-- 5. User watchlist (linked to Supabase Auth)
-- ============================================================
CREATE TABLE IF NOT EXISTS user_watchlist (
    user_id     UUID NOT NULL,         -- Supabase Auth user ID
    ticker      VARCHAR(10) NOT NULL,
    added_at    TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, ticker)
);

CREATE INDEX IF NOT EXISTS idx_watchlist_user ON user_watchlist (user_id);

-- ============================================================
-- 6. Tracked tickers (aggregated from all users' watchlists)
-- ============================================================
CREATE TABLE IF NOT EXISTS tracked_tickers (
    ticker              VARCHAR(10) PRIMARY KEY,
    follower_count      INTEGER DEFAULT 1,
    last_news_fetch     TIMESTAMPTZ,
    last_financial_fetch TIMESTAMPTZ,
    last_filing_fetch   TIMESTAMPTZ,
    is_active           BOOLEAN DEFAULT TRUE
);

-- ============================================================
-- 7. Row Level Security (RLS) for Supabase
-- ============================================================
-- Users can only see/modify their own watchlist
ALTER TABLE user_watchlist ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own watchlist"
    ON user_watchlist FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert to own watchlist"
    ON user_watchlist FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can delete from own watchlist"
    ON user_watchlist FOR DELETE
    USING (auth.uid() = user_id);

-- Service role can access all data (for ingestion pipeline)
-- No RLS needed on documents, earnings, price_snapshot, tracked_tickers
-- as they are shared read-only data.

-- ============================================================
-- 8. Helper function: semantic search
-- ============================================================
CREATE OR REPLACE FUNCTION search_documents(
    query_embedding VECTOR(384),
    match_ticker    TEXT DEFAULT NULL,
    match_doc_type  TEXT DEFAULT NULL,
    match_count     INT DEFAULT 5
)
RETURNS TABLE (
    id          TEXT,
    content     TEXT,
    ticker      VARCHAR(10),
    date        VARCHAR(10),
    source      VARCHAR(20),
    doc_type    VARCHAR(30),
    title       TEXT,
    similarity  FLOAT
)
LANGUAGE plpgsql
AS $$
BEGIN
    RETURN QUERY
    SELECT
        d.id,
        d.content,
        d.ticker,
        d.date,
        d.source,
        d.doc_type,
        d.title,
        1 - (d.embedding <=> query_embedding) AS similarity
    FROM documents d
    WHERE
        (match_ticker IS NULL OR d.ticker = match_ticker)
        AND (match_doc_type IS NULL OR d.doc_type = match_doc_type)
    ORDER BY d.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;
