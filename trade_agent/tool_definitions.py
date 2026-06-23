"""Tool definitions for Claude function calling."""

TOOLS = [
    {
        "name": "get_quote",
        "description": "Get current quote and key stats for a stock ticker. Returns price, change, volume, market cap, PE ratio, 52-week range, sector, and more.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol (e.g., 'AAPL', 'MSFT')"
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "get_price_history",
        "description": "Get historical OHLCV price data for a stock. Useful for identifying trends and patterns over time.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                },
                "period": {
                    "type": "string",
                    "description": "Time period: '1d', '5d', '1mo', '3mo', '6mo', '1y', '2y', '5y', 'max'",
                    "default": "3mo"
                },
                "interval": {
                    "type": "string",
                    "description": "Data interval: '1m', '5m', '15m', '1h', '1d', '1wk', '1mo'",
                    "default": "1d"
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "get_fundamentals",
        "description": "Get detailed fundamental data including valuation ratios (PE, PEG, P/B, EV/EBITDA), growth metrics, profitability, balance sheet, and dividends.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "get_technical_indicators",
        "description": "Compute technical indicators for a stock: RSI, MACD, Bollinger Bands, SMAs (20/50/200), EMAs, ATR, volume analysis, and detected signals (oversold, overbought, golden/death cross, MACD crossovers, volume spikes).",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                },
                "period": {
                    "type": "string",
                    "description": "Lookback period for computing indicators: '3mo', '6mo', '1y'",
                    "default": "6mo"
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "scan_technicals",
        "description": "Scan multiple stocks for specific technical conditions. Use this to find stocks matching technical criteria across a universe. Returns matching stocks with their indicators.",
        "input_schema": {
            "type": "object",
            "properties": {
                "universe": {
                    "type": "string",
                    "description": "Stock universe to scan: 'sp500', 'nasdaq100', 'dow30', or comma-separated tickers"
                },
                "conditions": {
                    "type": "object",
                    "description": "Technical conditions to filter by",
                    "properties": {
                        "rsi_below": {"type": "number", "description": "RSI must be below this value (e.g., 30 for oversold)"},
                        "rsi_above": {"type": "number", "description": "RSI must be above this value (e.g., 70 for overbought)"},
                        "above_sma_200": {"type": "boolean", "description": "Price must be above 200-day SMA"},
                        "below_sma_200": {"type": "boolean", "description": "Price must be below 200-day SMA"},
                        "macd_bullish_cross": {"type": "boolean", "description": "MACD must have just crossed above signal line"},
                        "volume_spike_threshold": {"type": "number", "description": "Volume must be this many times above 20-day average (e.g., 2.0)"},
                        "price_above": {"type": "number", "description": "Price must be above this value"},
                        "price_below": {"type": "number", "description": "Price must be below this value"}
                    }
                }
            },
            "required": ["universe", "conditions"]
        }
    },
    {
        "name": "screen_stocks",
        "description": "Screen stocks against fundamental and valuation criteria. Use this to find stocks matching financial metrics across a universe. Runs in parallel for speed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "universe": {
                    "type": "string",
                    "description": "Stock universe to screen: 'sp500', 'nasdaq100', 'dow30', or comma-separated tickers"
                },
                "criteria": {
                    "type": "object",
                    "description": "Screening criteria",
                    "properties": {
                        "pe_below": {"type": "number", "description": "P/E ratio must be below this"},
                        "pe_above": {"type": "number", "description": "P/E ratio must be above this"},
                        "forward_pe_below": {"type": "number", "description": "Forward P/E must be below this"},
                        "peg_below": {"type": "number", "description": "PEG ratio must be below this"},
                        "price_to_book_below": {"type": "number", "description": "Price/Book must be below this"},
                        "market_cap_above": {"type": "number", "description": "Market cap must be above this (in dollars)"},
                        "market_cap_below": {"type": "number", "description": "Market cap must be below this"},
                        "revenue_growth_above": {"type": "number", "description": "Revenue growth must exceed this (decimal, e.g., 0.2 = 20%)"},
                        "earnings_growth_above": {"type": "number", "description": "Earnings growth must exceed this (decimal)"},
                        "profit_margin_above": {"type": "number", "description": "Profit margin must exceed this (decimal)"},
                        "roe_above": {"type": "number", "description": "Return on equity must exceed this (decimal)"},
                        "dividend_yield_above": {"type": "number", "description": "Dividend yield must exceed this (decimal, e.g., 0.03 = 3%)"},
                        "price_above": {"type": "number", "description": "Stock price must be above this"},
                        "price_below": {"type": "number", "description": "Stock price must be below this"},
                        "near_52wk_low_pct": {"type": "number", "description": "Must be within this % of 52-week low"},
                        "near_52wk_high_pct": {"type": "number", "description": "Must be within this % of 52-week high"},
                        "recommendation": {"type": "string", "description": "Analyst consensus: 'buy', 'strong_buy', 'hold'"},
                        "sector": {"type": "string", "description": "Sector filter (e.g., 'Technology', 'Healthcare')"},
                        "industry": {"type": "string", "description": "Industry filter"}
                    }
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "default": 20
                }
            },
            "required": ["universe", "criteria"]
        }
    },
    {
        "name": "get_market_movers",
        "description": "Get today's top market movers - biggest gainers, losers, or most active stocks.",
        "input_schema": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "enum": ["gainers", "losers", "most_active"],
                    "description": "Type of movers to retrieve"
                },
                "count": {
                    "type": "integer",
                    "description": "Number of results",
                    "default": 20
                }
            },
            "required": ["direction"]
        }
    },
    {
        "name": "get_stock_news",
        "description": "Get recent news articles for a stock. Useful for understanding catalysts and sentiment.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                },
                "count": {
                    "type": "integer",
                    "description": "Number of articles to return",
                    "default": 5
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "get_insider_trades",
        "description": "Get recent insider buying/selling activity for a stock. Insider buying can be a bullish signal.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "get_analyst_recommendations",
        "description": "Get analyst consensus, price targets, and recent recommendation changes for a stock.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "get_institutional_holders",
        "description": "Get major institutional and mutual fund holders of a stock. Shows who the big money is.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                }
            },
            "required": ["ticker"]
        }
    },
    {
        "name": "get_earnings_calendar",
        "description": "Get upcoming earnings date and recent earnings surprises (beats/misses) for a stock.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker symbol"
                }
            },
            "required": ["ticker"]
        }
    },
]
