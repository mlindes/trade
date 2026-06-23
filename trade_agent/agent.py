"""Agent loop - handles Claude function calling and tool dispatch."""

import json
import time

from anthropic import Anthropic, APIStatusError

from .tool_definitions import TOOLS
from .tools.market_data import (
    get_quote,
    get_price_history,
    get_fundamentals,
    get_market_movers,
    get_earnings_calendar,
)
from .tools.technicals import get_technical_indicators, scan_technicals
from .tools.screener import screen_stocks
from .tools.sentiment import (
    get_stock_news,
    get_insider_trades,
    get_analyst_recommendations,
    get_institutional_holders,
)
from .tools.universe import resolve_universe


SYSTEM_PROMPT = """\
You are a stock market research assistant. You help users identify trading opportunities, \
analyze stocks, screen for specific criteria, and understand market trends.

You have access to real-time market data, technical indicators, fundamental analysis, \
news, insider trading data, and analyst recommendations.

Guidelines:
- When the user asks a broad question (e.g., "find me oversold tech stocks"), use the \
scan_technicals or screen_stocks tools with appropriate filters.
- When analyzing a specific stock, gather multiple data points (quote, technicals, fundamentals, news).
- Always mention relevant risks alongside opportunities.
- Be concise but thorough. Present data in a structured way.
- If a scan will take time (many tickers), let the user know.
- For screening, use the appropriate universe. Default to the configured universe unless \
the user specifies otherwise.
- You can combine technical and fundamental screens by using multiple tools.

You do NOT execute trades. You provide analysis and ideas for the user to evaluate.
"""

# Retry config
MAX_RETRIES = 4
RETRY_BASE_DELAY = 2  # seconds, doubles each attempt


class OverloadedError(Exception):
    """Raised when all retries exhausted due to API overload."""
    pass


def dispatch_tool(name: str, input_data: dict, default_universe: str) -> str:
    """Execute a tool and return the JSON result."""
    try:
        if name == "get_quote":
            result = get_quote(input_data["ticker"])

        elif name == "get_price_history":
            result = get_price_history(
                input_data["ticker"],
                period=input_data.get("period", "3mo"),
                interval=input_data.get("interval", "1d"),
            )

        elif name == "get_fundamentals":
            result = get_fundamentals(input_data["ticker"])

        elif name == "get_technical_indicators":
            result = get_technical_indicators(
                input_data["ticker"],
                period=input_data.get("period", "6mo"),
            )

        elif name == "scan_technicals":
            universe = input_data.get("universe", default_universe)
            tickers = resolve_universe(universe)
            result = scan_technicals(tickers, input_data.get("conditions", {}))

        elif name == "screen_stocks":
            universe = input_data.get("universe", default_universe)
            tickers = resolve_universe(universe)
            result = screen_stocks(
                tickers,
                input_data.get("criteria", {}),
                max_results=input_data.get("max_results", 20),
            )

        elif name == "get_market_movers":
            result = get_market_movers(
                direction=input_data.get("direction", "gainers"),
                count=input_data.get("count", 20),
            )

        elif name == "get_stock_news":
            result = get_stock_news(
                input_data["ticker"],
                count=input_data.get("count", 5),
            )

        elif name == "get_insider_trades":
            result = get_insider_trades(input_data["ticker"])

        elif name == "get_analyst_recommendations":
            result = get_analyst_recommendations(input_data["ticker"])

        elif name == "get_institutional_holders":
            result = get_institutional_holders(input_data["ticker"])

        elif name == "get_earnings_calendar":
            result = get_earnings_calendar(input_data["ticker"])

        else:
            result = {"error": f"Unknown tool: {name}"}

        return json.dumps(result, default=str)

    except Exception as e:
        return json.dumps({"error": str(e)})


class TradeAgent:
    """Conversational stock screening agent using Claude function calling."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-6",
        default_universe: str = "sp500",
    ):
        self.client = Anthropic(api_key=api_key)
        self.model = model
        self.default_universe = default_universe
        self.messages: list[dict] = []

    def _call_api(self, stream_callback=None):
        """Call Claude API with retry logic for overloaded errors.
        
        Retries up to MAX_RETRIES times with exponential backoff on 529/overloaded.
        Raises OverloadedError if all retries exhausted.
        """
        for attempt in range(MAX_RETRIES + 1):
            try:
                return self.client.messages.create(
                    model=self.model,
                    max_tokens=4096,
                    system=SYSTEM_PROMPT,
                    tools=TOOLS,
                    messages=self.messages,
                )
            except APIStatusError as e:
                if e.status_code == 529 or "overloaded" in str(e).lower():
                    if attempt < MAX_RETRIES:
                        delay = RETRY_BASE_DELAY * (2 ** attempt)
                        if stream_callback:
                            stream_callback(
                                f"API overloaded, retrying in {delay}s "
                                f"(attempt {attempt + 1}/{MAX_RETRIES})..."
                            )
                        time.sleep(delay)
                    else:
                        raise OverloadedError(
                            f"API overloaded after {MAX_RETRIES} retries. "
                            f"Try switching models with /model <name>"
                        )
                else:
                    raise

    def chat(self, user_message: str, stream_callback=None) -> str:
        """Send a message and get a response, handling tool calls in a loop.

        Args:
            user_message: The user's query
            stream_callback: Optional callback for streaming status updates

        Returns the final text response.
        """
        self.messages.append({"role": "user", "content": user_message})

        while True:
            response = self._call_api(stream_callback=stream_callback)

            # Check if the response contains tool use
            if response.stop_reason == "tool_use":
                # Add assistant message with tool use blocks
                self.messages.append({
                    "role": "assistant",
                    "content": response.content,
                })

                # Process each tool call
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        if stream_callback:
                            stream_callback(
                                f"  [calling {block.name}("
                                f"{json.dumps(block.input, default=str)[:80]}...)]"
                            )

                        result = dispatch_tool(
                            block.name, block.input, self.default_universe
                        )

                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        })

                # Add tool results
                self.messages.append({
                    "role": "user",
                    "content": tool_results,
                })

            else:
                # Final response - extract text
                self.messages.append({
                    "role": "assistant",
                    "content": response.content,
                })

                text_parts = []
                for block in response.content:
                    if hasattr(block, "text"):
                        text_parts.append(block.text)

                return "\n".join(text_parts)

    def reset(self):
        """Clear conversation history."""
        self.messages = []
