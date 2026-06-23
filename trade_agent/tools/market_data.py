"""Market data tools - price, volume, fundamentals via yfinance."""

import json
from datetime import datetime, timedelta

import yfinance as yf
import pandas as pd


def get_quote(ticker: str) -> dict:
    """Get current quote data for a single ticker.
    
    Returns price, change, volume, market cap, PE, and other key stats.
    """
    stock = yf.Ticker(ticker)
    info = stock.info
    
    result = {
        "ticker": ticker.upper(),
        "name": info.get("shortName", ""),
        "price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "previous_close": info.get("previousClose"),
        "change_pct": None,
        "volume": info.get("volume"),
        "avg_volume": info.get("averageVolume"),
        "market_cap": info.get("marketCap"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "eps": info.get("trailingEps"),
        "dividend_yield": info.get("dividendYield"),
        "52wk_high": info.get("fiftyTwoWeekHigh"),
        "52wk_low": info.get("fiftyTwoWeekLow"),
        "50d_avg": info.get("fiftyDayAverage"),
        "200d_avg": info.get("twoHundredDayAverage"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
    }
    
    if result["price"] and result["previous_close"]:
        result["change_pct"] = round(
            (result["price"] - result["previous_close"]) / result["previous_close"] * 100, 2
        )
    
    return result


def get_price_history(
    ticker: str, period: str = "3mo", interval: str = "1d"
) -> list[dict]:
    """Get historical price data.
    
    Args:
        ticker: Stock symbol
        period: Time period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max)
        interval: Data interval (1m, 5m, 15m, 1h, 1d, 1wk, 1mo)
    
    Returns list of OHLCV bars.
    """
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period, interval=interval)
    
    if hist.empty:
        return []
    
    records = []
    for date, row in hist.iterrows():
        records.append({
            "date": date.strftime("%Y-%m-%d"),
            "open": round(row["Open"], 2),
            "high": round(row["High"], 2),
            "low": round(row["Low"], 2),
            "close": round(row["Close"], 2),
            "volume": int(row["Volume"]),
        })
    
    return records


def get_fundamentals(ticker: str) -> dict:
    """Get detailed fundamental data for a ticker.
    
    Returns financials, growth metrics, valuation ratios, balance sheet summary.
    """
    stock = yf.Ticker(ticker)
    info = stock.info
    
    return {
        "ticker": ticker.upper(),
        "name": info.get("shortName", ""),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        # Valuation
        "market_cap": info.get("marketCap"),
        "enterprise_value": info.get("enterpriseValue"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "peg_ratio": info.get("pegRatio"),
        "price_to_book": info.get("priceToBook"),
        "price_to_sales": info.get("priceToSalesTrailing12Months"),
        "ev_to_ebitda": info.get("enterpriseToEbitda"),
        # Profitability
        "profit_margin": info.get("profitMargins"),
        "operating_margin": info.get("operatingMargins"),
        "return_on_equity": info.get("returnOnEquity"),
        "return_on_assets": info.get("returnOnAssets"),
        # Growth
        "revenue_growth": info.get("revenueGrowth"),
        "earnings_growth": info.get("earningsGrowth"),
        "earnings_quarterly_growth": info.get("earningsQuarterlyGrowth"),
        # Income
        "revenue": info.get("totalRevenue"),
        "ebitda": info.get("ebitda"),
        "net_income": info.get("netIncomeToCommon"),
        "eps": info.get("trailingEps"),
        "forward_eps": info.get("forwardEps"),
        # Balance sheet
        "total_cash": info.get("totalCash"),
        "total_debt": info.get("totalDebt"),
        "debt_to_equity": info.get("debtToEquity"),
        "current_ratio": info.get("currentRatio"),
        "book_value": info.get("bookValue"),
        # Dividends
        "dividend_yield": info.get("dividendYield"),
        "payout_ratio": info.get("payoutRatio"),
        # Analyst
        "target_mean_price": info.get("targetMeanPrice"),
        "recommendation": info.get("recommendationKey"),
        "num_analysts": info.get("numberOfAnalystOpinions"),
    }


def get_market_movers(direction: str = "gainers", count: int = 20) -> list[dict]:
    """Get top market movers.
    
    Args:
        direction: 'gainers', 'losers', or 'most_active'
        count: Number of results to return
    """
    if direction == "gainers":
        url = "https://finance.yahoo.com/gainers"
    elif direction == "losers":
        url = "https://finance.yahoo.com/losers"
    else:
        url = "https://finance.yahoo.com/most-active"
    
    try:
        tables = pd.read_html(url)
        if not tables:
            return []
        df = tables[0].head(count)
        return df.to_dict(orient="records")
    except Exception:
        # Fallback: use screener approach
        # Get S&P 500 and sort by daily change
        try:
            from .universe import get_sp500_tickers
            tickers = get_sp500_tickers()[:100]  # Sample for speed
            data = yf.download(tickers, period="2d", progress=False)
            if data.empty:
                return []
            
            closes = data["Close"]
            if len(closes) < 2:
                return []
            
            pct_change = ((closes.iloc[-1] - closes.iloc[-2]) / closes.iloc[-2] * 100)
            pct_change = pct_change.dropna()
            
            if direction == "gainers":
                sorted_tickers = pct_change.nlargest(count)
            elif direction == "losers":
                sorted_tickers = pct_change.nsmallest(count)
            else:
                # Most active by absolute change
                sorted_tickers = pct_change.abs().nlargest(count)
            
            results = []
            for ticker, change in sorted_tickers.items():
                results.append({
                    "ticker": ticker,
                    "change_pct": round(change, 2),
                    "price": round(closes.iloc[-1][ticker], 2) if ticker in closes.columns else None,
                })
            return results
        except Exception as e:
            return [{"error": str(e)}]


def get_earnings_calendar(ticker: str) -> dict:
    """Get upcoming and recent earnings info for a ticker."""
    stock = yf.Ticker(ticker)
    
    result = {"ticker": ticker.upper()}
    
    # Earnings dates
    try:
        cal = stock.calendar
        if cal is not None and not (isinstance(cal, pd.DataFrame) and cal.empty):
            if isinstance(cal, dict):
                result["next_earnings"] = str(cal.get("Earnings Date", ["Unknown"])[0]) if "Earnings Date" in cal else None
            else:
                result["next_earnings"] = str(cal)
    except Exception:
        result["next_earnings"] = None
    
    # Recent earnings surprises
    try:
        earnings = stock.earnings_history
        if earnings is not None and not earnings.empty:
            recent = earnings.tail(4).to_dict(orient="records")
            result["recent_earnings"] = recent
        else:
            result["recent_earnings"] = []
    except Exception:
        result["recent_earnings"] = []
    
    return result
