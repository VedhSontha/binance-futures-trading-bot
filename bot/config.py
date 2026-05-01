"""
Configuration management for the trading bot.
Loads settings from environment variables / .env file.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)


class Config:
    """Central configuration loaded from environment variables."""

    # API credentials
    API_KEY: str = os.getenv("BINANCE_API_KEY", "")
    API_SECRET: str = os.getenv("BINANCE_API_SECRET", "")

    # Testnet
    TESTNET_URL: str = os.getenv(
        "BINANCE_TESTNET_URL", "https://testnet.binancefuture.com"
    )

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "DEBUG")
    LOG_DIR: Path = Path(__file__).resolve().parent.parent / "logs"

    # Defaults
    DEFAULT_SYMBOL: str = "BTCUSDT"

    @classmethod
    def validate(cls) -> None:
        """Ensure required config values are present."""
        if not cls.API_KEY or cls.API_KEY == "your_api_key_here":
            print(
                "\n❌  BINANCE_API_KEY not set. "
                "Copy .env.example → .env and add your testnet keys.\n"
            )
            sys.exit(1)
        if not cls.API_SECRET or cls.API_SECRET == "your_api_secret_here":
            print(
                "\n❌  BINANCE_API_SECRET not set. "
                "Copy .env.example → .env and add your testnet keys.\n"
            )
            sys.exit(1)
