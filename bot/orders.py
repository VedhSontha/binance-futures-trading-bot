"""
Order placement logic and result formatting.
Bridges validated user input → Binance API client → formatted output.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .client import BinanceClient

logger = logging.getLogger("trading_bot")
console = Console(force_terminal=True)


@dataclass
class OrderRequest:
    """Validated order parameters ready to send to the exchange."""
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: float | None = None
    stop_price: float | None = None


@dataclass
class OrderResponse:
    """Parsed response from a successful order placement."""
    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    price: str
    stop_price: str
    time_in_force: str
    update_time: int
    raw: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_api_response(cls, data: dict) -> "OrderResponse":
        """Parse a Binance API order response into an OrderResponse.
        
        Handles both regular orders (orderId, status) and
        algo/conditional orders (algoId, algoStatus, triggerPrice).
        """
        # Algo orders (STOP_MARKET, TAKE_PROFIT) use different field names
        order_id = data.get("orderId") or data.get("algoId", 0)
        status = data.get("status") or data.get("algoStatus", "")
        order_type = data.get("type") or data.get("orderType", "")
        stop_price = data.get("stopPrice") or data.get("triggerPrice", "0")
        orig_qty = data.get("origQty") or data.get("quantity", "0")

        return cls(
            order_id=int(order_id),
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=order_type,
            status=status,
            orig_qty=orig_qty,
            executed_qty=data.get("executedQty", "0"),
            avg_price=data.get("avgPrice", "0"),
            price=data.get("price", "0"),
            stop_price=stop_price,
            time_in_force=data.get("timeInForce", ""),
            update_time=data.get("updateTime", 0),
            raw=data,
        )


def display_order_request(req: OrderRequest) -> None:
    """Print a formatted order request summary before execution."""
    table = Table(
        title="Order Request",
        show_header=False,
        border_style="cyan",
        title_style="bold cyan",
    )
    table.add_column("Field", style="dim")
    table.add_column("Value", style="bold white")

    table.add_row("Symbol", req.symbol)
    table.add_row("Side", f"[green]{req.side}[/green]" if req.side == "BUY" else f"[red]{req.side}[/red]")
    table.add_row("Type", req.order_type)
    table.add_row("Quantity", str(req.quantity))
    
    if req.price is not None:
        table.add_row("Price", f"${req.price:,.2f}")
    if req.stop_price is not None:
        table.add_row("Stop Price", f"${req.stop_price:,.2f}")

    console.print()
    console.print(table)


def display_order_response(resp: OrderResponse) -> None:
    """Print a formatted order response with status highlighting."""
    # Determine status color
    status_color = {
        "NEW": "yellow",
        "FILLED": "green",
        "PARTIALLY_FILLED": "cyan",
        "CANCELED": "red",
        "EXPIRED": "red",
    }.get(resp.status, "white")

    table = Table(
        title="Order Response",
        show_header=False,
        border_style="green",
        title_style="bold green",
    )
    table.add_column("Field", style="dim")
    table.add_column("Value", style="bold white")

    table.add_row("Order ID", str(resp.order_id))
    table.add_row("Symbol", resp.symbol)
    table.add_row(
        "Side",
        f"[green]{resp.side}[/green]" if resp.side == "BUY" else f"[red]{resp.side}[/red]",
    )
    table.add_row("Type", resp.order_type)
    table.add_row("Status", f"[{status_color}]{resp.status}[/{status_color}]")
    table.add_row("Ordered Qty", resp.orig_qty)
    table.add_row("Executed Qty", resp.executed_qty)
    
    if float(resp.avg_price) > 0:
        table.add_row("Avg Price", f"${float(resp.avg_price):,.2f}")
    if float(resp.price) > 0:
        table.add_row("Limit Price", f"${float(resp.price):,.2f}")
    if float(resp.stop_price) > 0:
        table.add_row("Stop Price", f"${float(resp.stop_price):,.2f}")
    
    if resp.time_in_force:
        table.add_row("Time in Force", resp.time_in_force)

    console.print()
    console.print(table)


def place_market_order(client: BinanceClient, req: OrderRequest) -> OrderResponse:
    """Place a MARKET order and return the parsed response."""
    logger.info(f"Placing MARKET order: {req.side} {req.quantity} {req.symbol}")
    
    result = client.place_order(
        symbol=req.symbol,
        side=req.side,
        type="MARKET",
        quantity=req.quantity,
    )
    
    response = OrderResponse.from_api_response(result)
    logger.info(
        f"MARKET order result: id={response.order_id} "
        f"status={response.status} filled={response.executed_qty}"
    )
    return response


def place_limit_order(client: BinanceClient, req: OrderRequest) -> OrderResponse:
    """Place a LIMIT order and return the parsed response."""
    logger.info(
        f"Placing LIMIT order: {req.side} {req.quantity} {req.symbol} "
        f"@ ${req.price}"
    )
    
    result = client.place_order(
        symbol=req.symbol,
        side=req.side,
        type="LIMIT",
        quantity=req.quantity,
        price=str(req.price),
        timeInForce="GTC",
    )
    
    response = OrderResponse.from_api_response(result)
    logger.info(
        f"LIMIT order result: id={response.order_id} "
        f"status={response.status} price={response.price}"
    )
    return response


def place_stop_market_order(client: BinanceClient, req: OrderRequest) -> OrderResponse:
    """Place a STOP_MARKET order and return the parsed response."""
    logger.info(
        f"Placing STOP_MARKET order: {req.side} {req.quantity} {req.symbol} "
        f"trigger @ ${req.stop_price}"
    )
    
    result = client.place_order(
        symbol=req.symbol,
        side=req.side,
        type="STOP_MARKET",
        quantity=req.quantity,
        stopPrice=str(req.stop_price),
    )
    
    response = OrderResponse.from_api_response(result)
    logger.info(
        f"STOP_MARKET order result: id={response.order_id} "
        f"status={response.status} stopPrice={response.stop_price}"
    )
    return response


def execute_order(client: BinanceClient, req: OrderRequest) -> OrderResponse:
    """
    Route an order request to the correct placement function.
    This is the main entry point for order execution.
    """
    dispatch = {
        "MARKET": place_market_order,
        "LIMIT": place_limit_order,
        "STOP_MARKET": place_stop_market_order,
    }
    
    handler = dispatch.get(req.order_type)
    if not handler:
        raise ValueError(f"Unsupported order type: {req.order_type}")
    
    return handler(client, req)
