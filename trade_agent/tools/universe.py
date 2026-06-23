"""Universe management - provides lists of tickers to scan."""

import yfinance as yf
import pandas as pd


def get_sp500_tickers() -> list[str]:
    """Fetch current S&P 500 constituents from Wikipedia."""
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    table = pd.read_html(url)[0]
    return sorted(table["Symbol"].str.replace(".", "-", regex=False).tolist())


def get_nasdaq100_tickers() -> list[str]:
    """Fetch Nasdaq-100 constituents."""
    url = "https://en.wikipedia.org/wiki/Nasdaq-100"
    tables = pd.read_html(url)
    for table in tables:
        if "Ticker" in table.columns:
            return sorted(table["Ticker"].tolist())
        if "Symbol" in table.columns:
            return sorted(table["Symbol"].tolist())
    # Fallback
    return get_sp500_tickers()[:100]


def get_dow30_tickers() -> list[str]:
    """Fetch Dow Jones 30 constituents."""
    url = "https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average"
    tables = pd.read_html(url)
    for table in tables:
        if "Symbol" in table.columns:
            return sorted(table["Symbol"].tolist())
    return []


def resolve_universe(universe: str) -> list[str]:
    """Resolve a universe name or comma-separated tickers into a list.
    
    Args:
        universe: One of 'sp500', 'nasdaq100', 'dow30', or comma-separated tickers
    """
    universe = universe.strip().lower()
    if universe == "sp500":
        return get_sp500_tickers()
    elif universe == "nasdaq100":
        return get_nasdaq100_tickers()
    elif universe == "dow30":
        return get_dow30_tickers()
    else:
        # Treat as comma-separated tickers
        return [t.strip().upper() for t in universe.split(",") if t.strip()]
