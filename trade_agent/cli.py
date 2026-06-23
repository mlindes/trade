"""CLI interface for the trade agent."""

import argparse
import os
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from .agent import TradeAgent, OverloadedError


console = Console()

# Models to suggest as fallbacks (ordered by preference)
FALLBACK_MODELS = [
    "claude-haiku-4-5-20251001",
    "claude-sonnet-4-5-20250929",
    "claude-sonnet-4-6",
    "claude-opus-4-6",
]


def print_status(msg: str):
    """Print a tool call status message."""
    console.print(f"  [dim]{msg}[/dim]")


def prompt_model_switch(agent: TradeAgent) -> bool:
    """Prompt user to switch to a different model after overload failure.
    
    Returns True if model was switched, False if user declined.
    """
    alternatives = [m for m in FALLBACK_MODELS if m != agent.model]
    
    console.print(f"[yellow]Current model ({agent.model}) is overloaded.[/yellow]")
    console.print("[yellow]Available alternatives:[/yellow]")
    for i, model in enumerate(alternatives, 1):
        console.print(f"  [cyan]{i}[/cyan]. {model}")
    console.print(f"  [cyan]0[/cyan]. Keep current model and retry later")
    
    try:
        choice = console.input("[bold]Switch to> [/bold]").strip()
        if choice == "0" or not choice:
            return False
        idx = int(choice) - 1
        if 0 <= idx < len(alternatives):
            agent.model = alternatives[idx]
            console.print(f"[dim]Switched to: {agent.model}[/dim]")
            return True
        else:
            console.print("[dim]Invalid choice, keeping current model.[/dim]")
            return False
    except (ValueError, EOFError):
        return False


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Conversational stock screening agent powered by Claude"
    )
    parser.add_argument(
        "--universe", "-u",
        default=os.getenv("DEFAULT_UNIVERSE", "sp500"),
        help="Default stock universe: sp500, nasdaq100, dow30, or comma-separated tickers"
    )
    parser.add_argument(
        "--model", "-m",
        default=os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"),
        help="Claude model to use"
    )
    parser.add_argument(
        "query",
        nargs="*",
        help="Optional: run a single query and exit (non-interactive mode)"
    )

    args = parser.parse_args()

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[red]Error:[/red] ANTHROPIC_API_KEY not set.")
        console.print("Set it in .env file or export ANTHROPIC_API_KEY=sk-ant-...")
        sys.exit(1)

    agent = TradeAgent(
        api_key=api_key,
        model=args.model,
        default_universe=args.universe,
    )

    # Single query mode
    if args.query:
        query = " ".join(args.query)
        console.print(f"[bold]Query:[/bold] {query}")
        try:
            response = agent.chat(query, stream_callback=print_status)
            console.print(Markdown(response))
        except OverloadedError as e:
            console.print(f"[red]Error:[/red] {e}")
            sys.exit(1)
        return

    # Interactive mode
    console.print(Panel(
        "[bold]Trade Agent[/bold] - Stock Screening Assistant\n\n"
        f"Universe: [cyan]{args.universe}[/cyan] | Model: [cyan]{args.model}[/cyan]\n\n"
        "Commands:\n"
        "  [dim]/reset[/dim]      - Clear conversation history\n"
        "  [dim]/model X[/dim]    - Switch Claude model\n"
        "  [dim]/universe X[/dim] - Change default universe\n"
        "  [dim]/quit[/dim]       - Exit\n\n"
        "Ask anything about stocks, e.g.:\n"
        '  "Find oversold tech stocks with strong fundamentals"\n'
        '  "What are today\'s biggest gainers?"\n'
        '  "Analyze NVDA - technicals and sentiment"',
        title="Welcome",
        border_style="blue",
    ))

    while True:
        try:
            user_input = console.input("\n[bold green]You>[/bold green] ").strip()

            if not user_input:
                continue

            if user_input.lower() in ("/quit", "/exit", "/q"):
                console.print("[dim]Goodbye![/dim]")
                break

            if user_input.lower() == "/reset":
                agent.reset()
                console.print("[dim]Conversation cleared.[/dim]")
                continue

            if user_input.lower().startswith("/model"):
                parts = user_input.split(maxsplit=1)
                if len(parts) > 1:
                    agent.model = parts[1].strip()
                    console.print(f"[dim]Model set to: {agent.model}[/dim]")
                else:
                    console.print(f"[dim]Current model: {agent.model}[/dim]")
                continue

            if user_input.lower().startswith("/universe"):
                parts = user_input.split(maxsplit=1)
                if len(parts) > 1:
                    agent.default_universe = parts[1].strip()
                    console.print(f"[dim]Universe set to: {agent.default_universe}[/dim]")
                else:
                    console.print(f"[dim]Current universe: {agent.default_universe}[/dim]")
                continue

            # Process the query
            console.print("[dim]Working...[/dim]")
            response = agent.chat(user_input, stream_callback=print_status)
            console.print(Markdown(response))

        except OverloadedError:
            # Remove the failed user message so we can retry cleanly
            if agent.messages and agent.messages[-1].get("role") == "user":
                last_msg = agent.messages.pop()
            else:
                last_msg = None

            switched = prompt_model_switch(agent)
            if switched and last_msg:
                # Retry with new model
                console.print("[dim]Retrying with new model...[/dim]")
                agent.messages.append(last_msg)
                try:
                    response = agent.chat.__wrapped__(agent, last_msg["content"], stream_callback=print_status)
                except AttributeError:
                    # Re-send by putting message back and calling chat
                    # Message already appended above, but chat() will append again - fix:
                    agent.messages.pop()
                    try:
                        response = agent.chat(last_msg["content"], stream_callback=print_status)
                        console.print(Markdown(response))
                    except OverloadedError:
                        console.print("[red]Still overloaded. Try again later or switch models with /model <name>[/red]")

        except KeyboardInterrupt:
            console.print("\n[dim]Use /quit to exit[/dim]")
            continue

        except EOFError:
            break

        except Exception as e:
            console.print(f"[red]Error:[/red] {e}")


if __name__ == "__main__":
    main()
