"""
Data Ingestion Script
Called by GitHub Actions cron job every 6 hours.
Also can be run manually: python -m scripts.ingest

Usage:
    python -m scripts.ingest              # Ingest all active tickers
    python -m scripts.ingest --ticker AAPL  # Ingest specific ticker
    python -m scripts.ingest --initial TSLA # Deep initial ingest
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingestion.pipeline import IngestionPipeline
from store.db import DatabaseStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="QuantAgent Data Ingestion")
    parser.add_argument(
        "--ticker", type=str, help="Specific ticker to ingest"
    )
    parser.add_argument(
        "--initial", type=str, help="Run initial deep ingest for a new ticker"
    )
    args = parser.parse_args()

    pipeline = IngestionPipeline()
    db = DatabaseStore()

    if args.initial:
        # Initial deep ingest for a new ticker
        ticker = args.initial.upper()
        logger.info(f"Running initial ingest for {ticker}")
        result = pipeline.run_initial_ingest(ticker)
        logger.info(f"Initial ingest result: {result}")

    elif args.ticker:
        # Ingest specific ticker
        ticker = args.ticker.upper()
        logger.info(f"Ingesting data for {ticker}")
        result = pipeline.run_full_ingest([ticker])
        logger.info(f"Ingest result: {result}")

    else:
        # Default: ingest all active tickers
        tickers = db.get_active_tickers()
        if not tickers:
            logger.warning("No active tickers found. Nothing to ingest.")
            return

        logger.info(f"Ingesting data for {len(tickers)} active tickers: {tickers}")
        result = pipeline.run_full_ingest(tickers)
        logger.info(f"Full ingest result: {result}")

        if result["errors"]:
            logger.warning(f"Errors during ingestion: {result['errors']}")
            # Exit with error code if there were failures
            sys.exit(1)


if __name__ == "__main__":
    main()
