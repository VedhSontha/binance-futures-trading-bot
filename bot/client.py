"""
Binance Futures Testnet API client.
Wraps python-binance with logging, error handling, and retry logic.
"""

import logging
import time
from typing import Any

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from .config import Config
from .exceptions import (
    APIConnectionError,
    InsufficientBalanceError,
    OrderPlacementError,
    SymbolNotFoundError,
)

logger = logging.getLogger("trading_bot")


class BinanceClient:
    """
    Wrapper around python-binance for Binance Futures Testnet.
    
    Provides:
      - Order placement (market, limit, stop-market)
      - Account info retrieval
      - Ticker price lookup
      - Automatic retry on transient failures
      - Comprehensive logging of all API interactions
    """

    MAX_RETRIES = 3
    RETRY_DELAY = 1.0  # seconds, doubles each retry

    def __init__(self) -> None:
        """Initialize the Binance Futures Testnet client."""
        Config.validate()
        
        logger.info("Connecting to Binance Futures Testnet...")
        logger.debug(f"Testnet URL: {Config.TESTNET_URL}")
        
        try:
            self._client = Client(
                api_key=Config.API_KEY,
                api_secret=Config.API_SECRET,
                testnet=True,
            )
            # Verify connectivity
            self._client.futures_ping()
            logger.info("[OK] Connected to Binance Futures Testnet")
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            raise APIConnectionError(
                f"Could not connect to Binance Futures Testnet: {e}"
            )

    def _retry(self, operation: str, func, **kwargs) -> Any:
        """
        Execute an API call with retry logic.
        Retries up to MAX_RETRIES times with exponential backoff.
        """
        last_error = None
        
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                logger.debug(
                    f"API call [{operation}] attempt {attempt}/{self.MAX_RETRIES} "
                    f"params={kwargs}"
                )
                result = func(**kwargs)
                logger.debug(f"API response [{operation}]: {result}")
                return result
            
            except BinanceAPIException as e:
                logger.warning(
                    f"API error [{operation}] attempt {attempt}: "
                    f"code={e.code} msg={e.message}"
                )
                last_error = e
                
                # Don't retry client errors (4xx) — they won't change
                if e.code in (-1121,):  # BAD_SYMBOL
                    raise SymbolNotFoundError(
                        f"Symbol not found on exchange: {e.message}",
                        details={"code": e.code},
                    )
                if e.code in (-2019,):  # INSUFFICIENT_MARGIN
                    raise InsufficientBalanceError(
                        f"Insufficient balance: {e.message}",
                        details={"code": e.code},
                    )
                if e.code < 0:
                    # Negative codes are client errors — don't retry
                    raise OrderPlacementError(
                        f"{e.message}",
                        details={"code": e.code},
                    )
                
                # Retry on server errors
                delay = self.RETRY_DELAY * (2 ** (attempt - 1))
                logger.info(f"Retrying in {delay}s...")
                time.sleep(delay)
            
            except BinanceRequestException as e:
                logger.warning(
                    f"Request error [{operation}] attempt {attempt}: {e}"
                )
                last_error = e
                delay = self.RETRY_DELAY * (2 ** (attempt - 1))
                logger.info(f"Retrying in {delay}s...")
                time.sleep(delay)
            
            except Exception as e:
                logger.error(f"Unexpected error [{operation}]: {e}")
                raise APIConnectionError(
                    f"Unexpected error during {operation}: {e}"
                )
        
        # All retries exhausted
        raise OrderPlacementError(
            f"Failed after {self.MAX_RETRIES} attempts: {last_error}",
            details={"operation": operation},
        )

    def place_order(self, **params) -> dict:
        """
        Place a futures order on the testnet.
        
        Args:
            symbol: Trading pair (e.g., BTCUSDT)
            side: BUY or SELL
            type: MARKET, LIMIT, or STOP_MARKET
            quantity: Order quantity
            price: Limit price (for LIMIT orders)
            stopPrice: Stop trigger price (for STOP_MARKET orders)
            timeInForce: GTC, IOC, etc. (for LIMIT orders)
        
        Returns:
            dict with order response from Binance
        """
        logger.info(f"[ORDER] Placing order: {params.get('side')} {params.get('quantity')} "
            f"{params.get('symbol')} @ {params.get('type')}"
        )
        
        return self._retry(
            operation="place_order",
            func=self._client.futures_create_order,
            **params,
        )

    def get_account_info(self) -> dict:
        """Fetch futures account information (balances, positions)."""
        logger.debug("Fetching account info...")
        return self._retry(
            operation="get_account_info",
            func=self._client.futures_account,
        )

    def get_account_balance(self) -> list[dict]:
        """Fetch futures account balances."""
        logger.debug("Fetching account balances...")
        return self._retry(
            operation="get_account_balance",
            func=self._client.futures_account_balance,
        )

    def get_ticker_price(self, symbol: str) -> dict:
        """Get current price for a symbol."""
        logger.debug(f"Fetching ticker price for {symbol}...")
        return self._retry(
            operation="get_ticker_price",
            func=self._client.futures_symbol_ticker,
            symbol=symbol,
        )

    def get_open_orders(self, symbol: str | None = None) -> list[dict]:
        """Fetch all open orders, optionally filtered by symbol."""
        logger.debug(f"Fetching open orders (symbol={symbol})...")
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._retry(
            operation="get_open_orders",
            func=self._client.futures_get_open_orders,
            **params,
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order by ID."""
        logger.info(f"[CANCEL] Cancelling order {order_id} on {symbol}")
        return self._retry(
            operation="cancel_order",
            func=self._client.futures_cancel_order,
            symbol=symbol,
            orderId=order_id,
        )

    def get_exchange_info(self) -> dict:
        """Get exchange trading rules and symbol info."""
        return self._retry(
            operation="get_exchange_info",
            func=self._client.futures_exchange_info,
        )
