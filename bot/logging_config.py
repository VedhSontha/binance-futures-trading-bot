"""
Logging configuration for the trading bot.
Dual output: colored console (INFO) + detailed file (DEBUG).
"""

import logging
import sys
from datetime import datetime
from pathlib import Path

from rich.logging import RichHandler

from .config import Config


def setup_logging() -> logging.Logger:
    """
    Configure and return the application logger.
    
    Creates two handlers:
      - Console: colored output via Rich, INFO level
      - File: detailed timestamped entries, DEBUG level
    
    Log files are stored in /logs/ with date-stamped names.
    """
    # Ensure log directory exists
    log_dir = Config.LOG_DIR
    log_dir.mkdir(exist_ok=True)

    # Create logger
    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers on re-init
    if logger.handlers:
        return logger

    # ── Console handler (Rich) ──────────────────────────────
    console_handler = RichHandler(
        level=logging.INFO,
        rich_tracebacks=True,
        markup=True,
        show_time=True,
        show_path=False,
    )
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console_handler)

    # ── File handler (detailed) ─────────────────────────────
    log_filename = f"trading_bot_{datetime.now().strftime('%Y-%m-%d')}.log"
    file_handler = logging.FileHandler(
        log_dir / log_filename,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    logger.debug("Logging initialized — console=INFO, file=DEBUG")
    return logger
