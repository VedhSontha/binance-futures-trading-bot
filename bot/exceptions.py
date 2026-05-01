"""
Custom exception hierarchy for the trading bot.
Provides granular error types for clean error handling.
"""


class TradingBotError(Exception):
    """Base exception for all trading bot errors."""

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(TradingBotError):
    """Raised when user input fails validation."""
    pass


class APIConnectionError(TradingBotError):
    """Raised when the Binance API is unreachable."""
    pass


class OrderPlacementError(TradingBotError):
    """Raised when an order fails to execute on the exchange."""
    pass


class InsufficientBalanceError(TradingBotError):
    """Raised when account balance is too low for the order."""
    pass


class SymbolNotFoundError(TradingBotError):
    """Raised when the trading symbol does not exist."""
    pass
