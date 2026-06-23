"""Screener tool - flexible multi-criteria stock screening."""

import yfinance as yf
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed


def screen_stocks(
    tickers: list[str],
    criteria: dict,
    max_results: int = 20,
) -> list[dict]:
    """Screen stocks against multiple fundamental and technical criteria.
    
    Args:
        tickers: List of stock symbols to screen
        criteria: Filtering criteria. Supported keys:
            Valuation:
                - pe_below: float
                - pe_above: float
                - forward_pe_below: float
                - peg_below: float
                - price_to_book_below: float
                - market_cap_above: float (in dollars)
                - market_cap_below: float
            Growth:
                - revenue_growth_above: float (decimal, e.g., 0.2 for 20%)
                - earnings_growth_above: float
            Profitability:
                - profit_margin_above: float
                - roe_above: float (return on equity)
            Dividends:
                - dividend_yield_above: float
            Price:
                - price_above: float
                - price_below: float
                - near_52wk_low_pct: float (within X% of 52-week low)
                - near_52wk_high_pct: float (within X% of 52-week high)
            Analyst:
                - recommendation: str ('buy', 'strong_buy', 'hold')
            Sector:
                - sector: str (e.g., 'Technology', 'Healthcare')
                - industry: str
        max_results: Maximum number of results to return
    
    Returns list of matching stocks with key data.
    """
    results = []
    
    def check_ticker(ticker):
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            if not info or not info.get("currentPrice") and not info.get("regularMarketPrice"):
                return None
            
            price = info.get("currentPrice") or info.get("regularMarketPrice")
            
            # Apply filters
            if "pe_below" in criteria:
                pe = info.get("trailingPE")
                if not pe or pe >= criteria["pe_below"]:
                    return None
            
            if "pe_above" in criteria:
                pe = info.get("trailingPE")
                if not pe or pe <= criteria["pe_above"]:
                    return None
            
            if "forward_pe_below" in criteria:
                fpe = info.get("forwardPE")
                if not fpe or fpe >= criteria["forward_pe_below"]:
                    return None
            
            if "peg_below" in criteria:
                peg = info.get("pegRatio")
                if not peg or peg >= criteria["peg_below"]:
                    return None
            
            if "price_to_book_below" in criteria:
                pb = info.get("priceToBook")
                if not pb or pb >= criteria["price_to_book_below"]:
                    return None
            
            if "market_cap_above" in criteria:
                mc = info.get("marketCap")
                if not mc or mc <= criteria["market_cap_above"]:
                    return None
            
            if "market_cap_below" in criteria:
                mc = info.get("marketCap")
                if not mc or mc >= criteria["market_cap_below"]:
                    return None
            
            if "revenue_growth_above" in criteria:
                rg = info.get("revenueGrowth")
                if not rg or rg <= criteria["revenue_growth_above"]:
                    return None
            
            if "earnings_growth_above" in criteria:
                eg = info.get("earningsGrowth")
                if not eg or eg <= criteria["earnings_growth_above"]:
                    return None
            
            if "profit_margin_above" in criteria:
                pm = info.get("profitMargins")
                if not pm or pm <= criteria["profit_margin_above"]:
                    return None
            
            if "roe_above" in criteria:
                roe = info.get("returnOnEquity")
                if not roe or roe <= criteria["roe_above"]:
                    return None
            
            if "dividend_yield_above" in criteria:
                dy = info.get("dividendYield")
                if not dy or dy <= criteria["dividend_yield_above"]:
                    return None
            
            if "price_above" in criteria:
                if not price or price <= criteria["price_above"]:
                    return None
            
            if "price_below" in criteria:
                if not price or price >= criteria["price_below"]:
                    return None
            
            if "near_52wk_low_pct" in criteria:
                low = info.get("fiftyTwoWeekLow")
                if not low or not price:
                    return None
                pct_above_low = (price - low) / low * 100
                if pct_above_low > criteria["near_52wk_low_pct"]:
                    return None
            
            if "near_52wk_high_pct" in criteria:
                high = info.get("fiftyTwoWeekHigh")
                if not high or not price:
                    return None
                pct_below_high = (high - price) / high * 100
                if pct_below_high > criteria["near_52wk_high_pct"]:
                    return None
            
            if "recommendation" in criteria:
                rec = info.get("recommendationKey", "")
                if criteria["recommendation"] not in rec:
                    return None
            
            if "sector" in criteria:
                sector = info.get("sector", "")
                if criteria["sector"].lower() not in sector.lower():
                    return None
            
            if "industry" in criteria:
                industry = info.get("industry", "")
                if criteria["industry"].lower() not in industry.lower():
                    return None
            
            # Passed all filters - return summary
            prev_close = info.get("previousClose")
            change_pct = None
            if price and prev_close:
                change_pct = round((price - prev_close) / prev_close * 100, 2)
            
            return {
                "ticker": ticker.upper(),
                "name": info.get("shortName", ""),
                "price": round(price, 2) if price else None,
                "change_pct": change_pct,
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "peg_ratio": info.get("pegRatio"),
                "revenue_growth": info.get("revenueGrowth"),
                "earnings_growth": info.get("earningsGrowth"),
                "profit_margin": info.get("profitMargins"),
                "roe": info.get("returnOnEquity"),
                "dividend_yield": info.get("dividendYield"),
                "52wk_high": info.get("fiftyTwoWeekHigh"),
                "52wk_low": info.get("fiftyTwoWeekLow"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "recommendation": info.get("recommendationKey"),
                "target_price": info.get("targetMeanPrice"),
            }
        
        except Exception:
            return None
    
    # Use thread pool for parallel fetching
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(check_ticker, t): t for t in tickers}
        
        for future in as_completed(futures):
            result = future.result()
            if result:
                results.append(result)
                if len(results) >= max_results:
                    break
    
    return results
