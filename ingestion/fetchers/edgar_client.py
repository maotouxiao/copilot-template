"""
SEC EDGAR Client
Fetches: 10-K, 10-Q filings full text via EDGAR FULL-TEXT SEARCH API.
API Docs: https://efts.sec.gov/LATEST/search-index?q=...
Rate Limit: 10 requests/second (no API key needed, but User-Agent required)
"""

import requests
import time
from config.settings import EDGAR_USER_AGENT


class EdgarClient:
    """Fetches SEC filings from EDGAR."""

    BASE_URL = "https://efts.sec.gov/LATEST/search-index"
    FILINGS_URL = "https://www.sec.gov/cgi-bin/browse-edgar"
    FULL_TEXT_SEARCH = "https://efts.sec.gov/LATEST/search-index"

    def __init__(self):
        self.headers = {
            "User-Agent": EDGAR_USER_AGENT,
            "Accept-Encoding": "gzip, deflate",
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def search_filings(
        self,
        ticker: str,
        filing_type: str = "10-K",
        limit: int = 5,
    ) -> list[dict]:
        """
        Search for recent filings of a given type.

        Args:
            ticker: Stock symbol (e.g. "AAPL")
            filing_type: "10-K", "10-Q", "8-K", etc.
            limit: Max number of filings to return

        Returns:
            List of filing metadata dicts with keys:
            [accession_no, filing_date, form_type, file_url]
        """
        # TODO: Implement EDGAR full-text search
        # Use https://efts.sec.gov/LATEST/search-index?q={ticker}&dateRange=custom&...
        # Parse results and return metadata
        raise NotImplementedError("search_filings not yet implemented")

    def get_filing_text(self, filing_url: str) -> str:
        """
        Download and extract plain text from a filing URL.

        Args:
            filing_url: Full URL to the filing document

        Returns:
            Raw text content of the filing
        """
        # Rate limit: 10 req/sec
        time.sleep(0.1)
        resp = self.session.get(filing_url)
        resp.raise_for_status()
        return resp.text

    def get_company_filings(
        self,
        cik: str,
        filing_type: str = "10-K",
        limit: int = 5,
    ) -> list[dict]:
        """
        Get filings by CIK number using EDGAR company API.

        Args:
            cik: Central Index Key (e.g. "0000320193" for Apple)
            filing_type: Form type filter
            limit: Max results

        Returns:
            List of filing metadata
        """
        url = f"https://data.sec.gov/submissions/CIK{cik.zfill(10)}.json"
        time.sleep(0.1)
        resp = self.session.get(url)
        resp.raise_for_status()
        data = resp.json()

        filings = data.get("filings", {}).get("recent", {})
        results = []
        forms = filings.get("form", [])
        dates = filings.get("filingDate", [])
        accessions = filings.get("accessionNumber", [])
        primary_docs = filings.get("primaryDocument", [])

        for i, form in enumerate(forms):
            if form == filing_type and len(results) < limit:
                acc_no = accessions[i].replace("-", "")
                results.append({
                    "accession_no": accessions[i],
                    "filing_date": dates[i],
                    "form_type": form,
                    "file_url": (
                        f"https://www.sec.gov/Archives/edgar/data/"
                        f"{cik.lstrip('0')}/{acc_no}/{primary_docs[i]}"
                    ),
                })
        return results
