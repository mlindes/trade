# Trade Agent

Conversational stock screening agent powered by Claude. Ask natural language questions about the market and get analysis backed by real data.

## Project Structure

```
trade/
├── .env.example             # Copy to .env and add your API key
├── .gitignore
├── Dockerfile               # Python 3.12 image with dependencies
├── Makefile                 # Build targets
├── docker-compose.yml       # Run the agent in a container
├── pyproject.toml           # Dependencies and project config
└── trade_agent/
    ├── __init__.py
    ├── agent.py             # Core agent loop (Claude function calling)
    ├── cli.py               # CLI / interactive interface
    ├── tool_definitions.py  # Tool schemas for Claude
    └── tools/
        ├── __init__.py
        ├── market_data.py   # Quotes, price history, fundamentals, movers
        ├── technicals.py    # RSI, MACD, Bollinger, SMAs, signal detection
        ├── screener.py      # Multi-criteria stock screening (parallel)
        ├── sentiment.py     # News, insider trades, analyst recs, holders
        └── universe.py      # S&P 500, Nasdaq 100, Dow 30, custom lists
```

## Setup

### 1. Set up your API key

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 2. Build the container

```bash
make build-trade-container
```

### 3. Run interactively

```bash
docker-compose run --rm trade
```

### 4. Run a single query

```bash
docker-compose run --rm trade python -m trade_agent.cli "find oversold tech stocks in the S&P 500"
docker-compose run --rm trade python -m trade_agent.cli -u nasdaq100 "show me stocks with MACD bullish crossover"
docker-compose run --rm trade python -m trade_agent.cli -u "AAPL,NVDA,MSFT,GOOGL,META" "compare these - which looks best technically?"
```

The `-u` flag sets the stock universe. Options: `sp500`, `nasdaq100`, `dow30`, or a comma-separated list of tickers.

### Interactive commands

| Command | Description |
|---|---|
| `/universe X` | Change default universe at runtime |
| `/reset` | Clear conversation history |
| `/quit` | Exit |

## Available Tools

The agent selects and chains these tools automatically based on your query.

| Tool | Description |
|---|---|
| `get_quote` | Current price, change, volume, market cap, PE, 52-week range |
| `get_price_history` | OHLCV data for any period and interval |
| `get_fundamentals` | Valuation ratios, growth metrics, margins, balance sheet, dividends |
| `get_technical_indicators` | RSI, MACD, Bollinger Bands, SMAs, ATR, and detected signals |
| `scan_technicals` | Scan an entire universe for technical conditions |
| `screen_stocks` | Multi-criteria fundamental screening (runs in parallel) |
| `get_market_movers` | Today's top gainers, losers, or most active stocks |
| `get_stock_news` | Recent news articles for a ticker |
| `get_insider_trades` | Insider buying and selling activity |
| `get_analyst_recommendations` | Consensus rating, price targets, recent upgrades/downgrades |
| `get_institutional_holders` | Major institutional and mutual fund holders |
| `get_earnings_calendar` | Upcoming earnings date and recent earnings surprises |

## Example Queries

```
"What are today's biggest gainers?"
"Find oversold tech stocks with strong earnings growth"
"Analyze NVDA - technicals, fundamentals, and sentiment"
"Show me S&P 500 stocks near their 52-week low with analyst buy ratings"
"Which Dow 30 stocks have the highest dividend yield?"
"Find stocks with unusual volume and a MACD bullish crossover"
```
