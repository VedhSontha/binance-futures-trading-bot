#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet Trading Bot.
Supports subcommands: order, account, price, cancel.

Usage:
    python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000
    python cli.py order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 100000
    python cli.py account
    python cli.py price --symbol BTCUSDT
    python cli.py cancel --symbol BTCUSDT --order-id 123456
"""

import argparse
import sys

import os

os.environ.setdefault("PYTHONIOENCODING", "utf-8")

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from bot.client import BinanceClient
from bot.exceptions import TradingBotError, ValidationError
from bot.logging_config import setup_logging
from bot.orders import (
    OrderRequest,
    display_order_request,
    display_order_response,
    execute_order,
)
from bot.validators import validate_all

console = Console(force_terminal=True)
logger = setup_logging()


# ─── Banner ────────────────────────────────────────────────

BANNER = """[bold cyan]
  +----------------------------------------------+
  |    Binance Futures Testnet Bot  v1.0          |
  |    USDT-M  -  Market / Limit / Stop           |
  +----------------------------------------------+
[/bold cyan]"""


def print_banner() -> None:
    console.print(BANNER)


# ─── Subcommand: order ─────────────────────────────────────

def cmd_order(args: argparse.Namespace) -> None:
    """Handle the 'order' subcommand — place a futures order."""
    print_banner()
    
    # Validate inputs
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as e:
        console.print(f"\n[bold red]Validation Error:[/bold red] {e.message}\n")
        logger.error(f"Validation failed: {e.message}")
        sys.exit(1)

    # Build order request
    req = OrderRequest(**validated)
    display_order_request(req)

    # Confirmation prompt
    if not args.yes:
        console.print()
        confirm = console.input(
            "[bold yellow]>> Place this order? (y/N): [/bold yellow]"
        )
        if confirm.lower() not in ("y", "yes"):
            console.print("\n[dim]Order cancelled by user.[/dim]\n")
            logger.info("Order cancelled by user")
            return

    # Connect and place order
    try:
        client = BinanceClient()
        response = execute_order(client, req)
        display_order_response(response)
        console.print(
            Panel(
                "[bold green]Order placed successfully![/bold green]",
                border_style="green",
            )
        )
    except TradingBotError as e:
        console.print(f"\n[bold red]Error:[/bold red] {e.message}\n")
        if e.details:
            console.print(f"[dim]Details: {e.details}[/dim]\n")
        logger.error(f"Order failed: {e.message} | details={e.details}")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Unexpected error:[/bold red] {e}\n")
        logger.exception(f"Unexpected error: {e}")
        sys.exit(1)


# ─── Subcommand: account ──────────────────────────────────

def cmd_account(args: argparse.Namespace) -> None:
    """Handle the 'account' subcommand — show balances."""
    print_banner()
    
    try:
        client = BinanceClient()
        balances = client.get_account_balance()
        
        # Filter non-zero balances
        active = [
            b for b in balances
            if float(b.get("balance", 0)) > 0
        ]
        
        if not active:
            console.print("\n[dim]No balances found.[/dim]\n")
            return
        
        table = Table(
            title="Account Balances",
            border_style="cyan",
            title_style="bold cyan",
        )
        table.add_column("Asset", style="bold white")
        table.add_column("Balance", style="green", justify="right")
        table.add_column("Available", style="yellow", justify="right")
        table.add_column("Unrealized PnL", justify="right")
        
        for b in active:
            pnl = float(b.get("crossUnPnl", 0))
            pnl_style = "green" if pnl >= 0 else "red"
            pnl_str = f"[{pnl_style}]{pnl:+,.4f}[/{pnl_style}]"
            
            table.add_row(
                b.get("asset", ""),
                f"{float(b.get('balance', 0)):,.4f}",
                f"{float(b.get('availableBalance', 0)):,.4f}",
                pnl_str,
            )
        
        console.print()
        console.print(table)
        console.print()
        
    except TradingBotError as e:
        console.print(f"\n[bold red]Error:[/bold red] {e.message}\n")
        logger.error(f"Account fetch failed: {e.message}")
        sys.exit(1)


# ─── Subcommand: price ────────────────────────────────────

def cmd_price(args: argparse.Namespace) -> None:
    """Handle the 'price' subcommand — get current price."""
    print_banner()
    
    symbol = args.symbol.upper()
    
    try:
        client = BinanceClient()
        ticker = client.get_ticker_price(symbol)
        
        price = float(ticker.get("price", 0))
        
        console.print()
        console.print(
            Panel(
                f"[bold white]{symbol}[/bold white]  "
                f"[bold green]${price:,.2f}[/bold green]",
                title="Current Price",
                border_style="cyan",
                title_align="left",
            )
        )
        console.print()
        
    except TradingBotError as e:
        console.print(f"\n[bold red]Error:[/bold red] {e.message}\n")
        logger.error(f"Price fetch failed: {e.message}")
        sys.exit(1)


# ─── Subcommand: cancel ───────────────────────────────────

def cmd_cancel(args: argparse.Namespace) -> None:
    """Handle the 'cancel' subcommand — cancel an open order."""
    print_banner()
    
    try:
        client = BinanceClient()
        result = client.cancel_order(
            symbol=args.symbol.upper(),
            order_id=args.order_id,
        )
        
        console.print()
        console.print(
            Panel(
                f"[bold green]Order {args.order_id} cancelled successfully.[/bold green]",
                border_style="green",
            )
        )
        console.print()
        logger.info(f"Cancelled order {args.order_id}: {result}")
        
    except TradingBotError as e:
        console.print(f"\n[bold red]Error:[/bold red] {e.message}\n")
        logger.error(f"Cancel failed: {e.message}")
        sys.exit(1)


# ─── Argument Parser ──────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Binance Futures Testnet Trading Bot (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Place a market buy order
  python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Place a limit sell order
  python cli.py order --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000

  # Place a stop-market order (bonus feature)
  python cli.py order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 100000

  # Check account balances
  python cli.py account

  # Get current price
  python cli.py price --symbol BTCUSDT

  # Cancel an order
  python cli.py cancel --symbol BTCUSDT --order-id 123456
        """,
    )
    
    subparsers = parser.add_subparsers(
        dest="command",
        help="Available commands",
    )

    # ── order ───────────────────────────────────────────
    order_parser = subparsers.add_parser(
        "order",
        help="Place a futures order",
        description="Place a MARKET, LIMIT, or STOP_MARKET order on Binance Futures Testnet.",
    )
    order_parser.add_argument(
        "--symbol", "-s",
        required=True,
        help="Trading pair symbol (e.g., BTCUSDT, ETHUSDT)",
    )
    order_parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order side: BUY or SELL",
    )
    order_parser.add_argument(
        "--type", "-t",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        help="Order type: MARKET, LIMIT, or STOP_MARKET",
    )
    order_parser.add_argument(
        "--quantity", "-q",
        required=True,
        type=float,
        help="Order quantity (e.g., 0.001 for BTC)",
    )
    order_parser.add_argument(
        "--price", "-p",
        type=float,
        default=None,
        help="Limit price (required for LIMIT orders)",
    )
    order_parser.add_argument(
        "--stop-price",
        type=float,
        default=None,
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    order_parser.add_argument(
        "--yes", "-y",
        action="store_true",
        help="Skip confirmation prompt",
    )
    order_parser.set_defaults(func=cmd_order)

    # ── account ─────────────────────────────────────────
    account_parser = subparsers.add_parser(
        "account",
        help="Show account balances",
    )
    account_parser.set_defaults(func=cmd_account)

    # ── price ───────────────────────────────────────────
    price_parser = subparsers.add_parser(
        "price",
        help="Get current price for a symbol",
    )
    price_parser.add_argument(
        "--symbol", "-s",
        default="BTCUSDT",
        help="Trading pair symbol (default: BTCUSDT)",
    )
    price_parser.set_defaults(func=cmd_price)

    # ── cancel ──────────────────────────────────────────
    cancel_parser = subparsers.add_parser(
        "cancel",
        help="Cancel an open order",
    )
    cancel_parser.add_argument(
        "--symbol", "-s",
        required=True,
        help="Trading pair symbol",
    )
    cancel_parser.add_argument(
        "--order-id",
        required=True,
        type=int,
        help="Order ID to cancel",
    )
    cancel_parser.set_defaults(func=cmd_cancel)

    return parser


# ─── Main ─────────────────────────────────────────────────

def main() -> None:
    """Entry point — parse args and dispatch to subcommand."""
    parser = build_parser()
    args = parser.parse_args()
    
    if not args.command:
        print_banner()
        parser.print_help()
        console.print(
            "\n[dim]Tip: Use 'python cli.py order --help' "
            "for order placement options.[/dim]\n"
        )
        sys.exit(0)
    
    args.func(args)


if __name__ == "__main__":
    main()
