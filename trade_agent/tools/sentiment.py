"""Sentiment and news tools."""

import requests
from datetime import datetime, timedelta


def get_stock_news(ticker: str, count: int = 5) -> list[dict]:
    """Get recent news for a ticker using yfinance.
    
    Args:
        ticker: Stock symbol
        count: Number of articles to return
    """
    import yfinance as yf
    
    stock = yf.Ticker(ticker)
    
    try:
        news = stock.news
        if not news:
            return []
        
        results = []
        for article in news[:count]:
            results.append({
                "title": article.get("title", ""),
                "publisher": article.get("publisher", ""),
                "link": article.get("link", ""),
                "published": article.get("providerPublishTime", ""),
                "type": article.get("type", ""),
            })
        return results
    except Exception:
        return []


def get_insider_trades(ticker: str) -> list[dict]:
    """Get recent insider trading activity for a ticker."""
    import yfinance as yf
    
    stock = yf.Ticker(ticker)
    
    try:
        insiders = stock.insider_transactions
        if insiders is None or insiders.empty:
            return []
        
        records = insiders.head(10).to_dict(orient="records")
        # Clean up datetime objects for JSON serialization
        for rec in records:
            for key, val in rec.items():
                if hasattr(val, "isoformat"):
                    rec[key] = val.isoformat()
        return records
    except Exception:
        return []


def get_analyst_recommendations(ticker: str) -> dict:
    """Get analyst recommendations and price targets for a ticker."""
    import yfinance as yf
    
    stock = yf.Ticker(ticker)
    info = stock.info
    
    result = {
        "ticker": ticker.upper(),
        "recommendation": info.get("recommendationKey"),
        "recommendation_mean": info.get("recommendationMean"),
        "num_analysts": info.get("numberOfAnalystOpinions"),
        "target_high": info.get("targetHighPrice"),
        "target_low": info.get("targetLowPrice"),
        "target_mean": info.get("targetMeanPrice"),
        "target_median": info.get("targetMedianPrice"),
        "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
    }
    
    # Calculate upside/downside
    if result["target_mean"] and result["current_price"]:
        result["upside_pct"] = round(
            (result["target_mean"] - result["current_price"]) / result["current_price"] * 100, 2
        )
    
    # Get recent recommendations history
    try:
        recs = stock.recommendations
        if recs is not None and not recs.empty:
            recent = recs.tail(5).to_dict(orient="records")
            for rec in recent:
                for key, val in rec.items():
                    if hasattr(val, "isoformat"):
                        rec[key] = val.isoformat()
            result["recent_recommendations"] = recent
        else:
            result["recent_recommendations"] = []
    except Exception:
        result["recent_recommendations"] = []
    
    return result


def get_institutional_holders(ticker: str) -> dict:
    """Get major institutional and mutual fund holders."""
    import yfinance as yf
    
    stock = yf.Ticker(ticker)
    
    result = {"ticker": ticker.upper()}
    
    try:
        inst = stock.institutional_holders
        if inst is not None and not inst.empty:
            records = inst.head(10).to_dict(orient="records")
            for rec in records:
                for key, val in rec.items():
                    if hasattr(val, "isoformat"):
                        rec[key] = val.isoformat()
            result["institutional_holders"] = records
        else:
            result["institutional_holders"] = []
    except Exception:
        result["institutional_holders"] = []
    
    try:
        mf = stock.mutualfund_holders
        if mf is not None and not mf.empty:
            records = mf.head(10).to_dict(orient="records")
            for rec in records:
                for key, val in rec.items():
                    if hasattr(val, "isoformat"):
                        rec[key] = val.isoformat()
            result["mutual_fund_holders"] = records
        else:
            result["mutual_fund_holders"] = []
    except Exception:
        result["mutual_fund_holders"] = []
    
    return result
