"""
Input validators for the trading bot.
All validation returns clean error messages for the CLI layer.
"""

from .exceptions import ValidationError

# Supported values
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """
    Validate a trading pair symbol.
    Must be non-empty, uppercase, and end with USDT (futures convention).
    """
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol cannot be empty.")
    
    symbol = symbol.strip().upper()
    
    if not symbol.isalpha():
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Must contain only letters (e.g., BTCUSDT)."
        )
    
    if not symbol.endswith("USDT"):
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Must be a USDT-M pair ending in USDT "
            f"(e.g., BTCUSDT, ETHUSDT)."
        )
    
    if len(symbol) < 5:
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Too short — expected format like BTCUSDT."
        )
    
    return symbol


def validate_side(side: str) -> str:
    """Validate order side (BUY or SELL)."""
    if not side or not side.strip():
        raise ValidationError("Side cannot be empty.")
    
    side = side.strip().upper()
    
    if side not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}"
        )
    
    return side


def validate_order_type(order_type: str) -> str:
    """Validate order type (MARKET, LIMIT, or STOP_MARKET)."""
    if not order_type or not order_type.strip():
        raise ValidationError("Order type cannot be empty.")
    
    order_type = order_type.strip().upper()
    
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}"
        )
    
    return order_type


def validate_quantity(quantity: float) -> float:
    """Validate order quantity — must be a positive number."""
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(
            f"Invalid quantity '{quantity}'. Must be a positive number."
        )
    
    if qty <= 0:
        raise ValidationError(
            f"Invalid quantity '{qty}'. Must be greater than 0."
        )
    
    return qty


def validate_price(price: float | None, order_type: str) -> float | None:
    """
    Validate price based on order type.
    - Required for LIMIT orders
    - Ignored for MARKET orders
    - Not used for STOP_MARKET (uses stop_price instead)
    """
    if order_type == "LIMIT":
        if price is None:
            raise ValidationError(
                "Price is required for LIMIT orders. Use --price to specify."
            )
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValidationError(
                f"Invalid price '{price}'. Must be a positive number."
            )
        if p <= 0:
            raise ValidationError(
                f"Invalid price '{p}'. Must be greater than 0."
            )
        return p
    
    return None


def validate_stop_price(stop_price: float | None, order_type: str) -> float | None:
    """
    Validate stop price — required only for STOP_MARKET orders.
    """
    if order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValidationError(
                "Stop price is required for STOP_MARKET orders. "
                "Use --stop-price to specify."
            )
        try:
            sp = float(stop_price)
        except (TypeError, ValueError):
            raise ValidationError(
                f"Invalid stop price '{stop_price}'. Must be a positive number."
            )
        if sp <= 0:
            raise ValidationError(
                f"Invalid stop price '{sp}'. Must be greater than 0."
            )
        return sp
    
    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> dict:
    """
    Run all validators and return a clean dict of validated params.
    Raises ValidationError with a descriptive message on failure.
    """
    validated_type = validate_order_type(order_type)
    
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validated_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, validated_type),
        "stop_price": validate_stop_price(stop_price, validated_type),
    }
