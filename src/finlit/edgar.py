"""Talk to SEC EDGAR — the free, public, no-API-key source of U.S. company filings.

Two endpoints do everything we need:

1. company_tickers.json — a map of ticker symbol -> CIK (the SEC's internal id).
2. companyfacts/CIK##########.json — EVERY number a company has ever reported in
   its filings, tagged with the standard XBRL accounting concept. This is the
   magic: it's already structured, so we never have to scrape a PDF.

SEC asks that automated clients send a descriptive User-Agent with a contact
address (see https://www.sec.gov/os/webmaster-faq#developers). Set one via the
FINLIT_USER_AGENT environment variable, e.g.:

    export FINLIT_USER_AGENT="yourname youremail@example.com"
"""

from __future__ import annotations

import gzip
import json
import os
from dataclasses import dataclass
from typing import Any, Dict
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

# A polite, honest default. Override with FINLIT_USER_AGENT to add your contact.
DEFAULT_USER_AGENT = (
    "finlit (open-source finance learning tool; "
    "https://github.com/lazydatalabs/economic-indicators)"
)


class EdgarError(RuntimeError):
    """Anything that goes wrong talking to EDGAR (network, HTTP, unknown ticker)."""


@dataclass
class Company:
    """A company plus the full blob of facts EDGAR has on file for it."""

    ticker: str
    cik: int
    name: str
    facts: Dict[str, Any]  # the raw companyfacts JSON, keyed by taxonomy -> concept

    @property
    def us_gaap(self) -> Dict[str, Any]:
        """The us-gaap concepts — where nearly all income/balance-sheet lines live."""
        return self.facts.get("facts", {}).get("us-gaap", {})


def _load_dotenv() -> None:
    """Populate os.environ from a `.env` file if one exists (searching upward).

    Keeps your SEC contact out of git: put FINLIT_USER_AGENT in a `.env` file
    (which `.gitignore` excludes) instead of committing it. Zero-dependency —
    a real KEY=VALUE parser in ~10 lines, no python-dotenv needed. Existing
    environment variables always win, so an explicit `export` still overrides.
    """
    directory = os.getcwd()
    while True:
        candidate = os.path.join(directory, ".env")
        if os.path.isfile(candidate):
            with open(candidate, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, _, value = line.partition("=")
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    os.environ.setdefault(key, value)  # don't clobber real env
            return
        parent = os.path.dirname(directory)
        if parent == directory:  # reached filesystem root
            return
        directory = parent


def _user_agent() -> str:
    _load_dotenv()
    return os.environ.get("FINLIT_USER_AGENT", "").strip() or DEFAULT_USER_AGENT


def _get_json(url: str) -> Any:
    """GET a URL and parse JSON, transparently handling gzip and giving clear errors."""
    request = Request(
        url,
        headers={
            "User-Agent": _user_agent(),
            "Accept-Encoding": "gzip, deflate",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            raw = response.read()
            if response.headers.get("Content-Encoding") == "gzip":
                raw = gzip.decompress(raw)
    except HTTPError as exc:
        if exc.code == 404:
            raise EdgarError(f"EDGAR returned 404 (not found) for {url}") from exc
        raise EdgarError(f"EDGAR HTTP {exc.code} for {url}: {exc.reason}") from exc
    except URLError as exc:
        raise EdgarError(f"Could not reach EDGAR at {url}: {exc.reason}") from exc
    return json.loads(raw)


def cik_for_ticker(ticker: str) -> tuple[int, str]:
    """Resolve a ticker symbol to its (CIK, official company name)."""
    ticker = ticker.strip().upper()
    table = _get_json(TICKERS_URL)
    # company_tickers.json is a dict keyed by an arbitrary index:
    #   {"0": {"cik_str": 320193, "ticker": "AAPL", "title": "Apple Inc."}, ...}
    for row in table.values():
        if str(row.get("ticker", "")).upper() == ticker:
            return int(row["cik_str"]), str(row.get("title", ticker))
    raise EdgarError(
        f"Ticker {ticker!r} not found in SEC's list. Note: many pure-play helium "
        "juniors file on the TSXV/ASX/JSE, not the SEC, so they won't appear here."
    )


def fetch_company(ticker: str) -> Company:
    """Resolve a ticker and download its full companyfacts blob from EDGAR."""
    cik, name = cik_for_ticker(ticker)
    facts = _get_json(COMPANYFACTS_URL.format(cik=cik))
    return Company(ticker=ticker.strip().upper(), cik=cik, name=name, facts=facts)
