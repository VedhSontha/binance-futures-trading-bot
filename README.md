# Binance Futures Testnet Trading Bot

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Binance](https://img.shields.io/badge/Binance-Futures%20Testnet-yellow?logo=binance)

A structured Python trading bot for placing orders on **Binance Futures Testnet (USDT-M)**. Supports Market, Limit, and Stop-Market orders with a clean CLI interface, comprehensive logging, and a lightweight web dashboard.

---

## Features

| Feature | Description |
|---------|-------------|
| **Market Orders** | Instant execution at current market price |
| **Limit Orders** | Place orders at a specific price with GTC time-in-force |
| **Stop-Market Orders** | Conditional orders that trigger at a stop price *(bonus)* |
| **CLI Interface** | Subcommands: `order`, `account`, `price`, `cancel` |
| **Enhanced CLI UX** | Rich-formatted tables, color-coded output, confirmation prompts *(bonus)* |
| **Web Dashboard** | Flask-based dark-themed UI for visual order placement *(bonus)* |
| **Dual Logging** | Console (INFO, colored) + file (DEBUG, timestamped) |
| **Error Handling** | Custom exception hierarchy, input validation, retry logic |
| **Retry Logic** | Exponential backoff for transient API failures |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package init
│   ├── config.py            # Environment config loader
│   ├── client.py            # Binance API wrapper with retry logic
│   ├── orders.py            # Order placement logic + display formatting
│   ├── validators.py        # Input validation (symbol, side, qty, price)
│   ├── exceptions.py        # Custom exception hierarchy
│   └── logging_config.py    # Dual-output logging setup
├── templates/
│   └── index.html           # Web dashboard template
├── logs/
│   └── sample_trading_bot.log  # Sample log output
├── cli.py                   # CLI entry point
├── dashboard.py             # Web dashboard entry point
├── .env.example             # Environment template
├── requirements.txt         # Python dependencies
├── .gitignore
└── README.md
```

---

## Quick Start

### 1. Clone & Install

```bash
git clone <repository-url>
cd trading_bot

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # macOS/Linux

pip install -r requirements.txt
```

### 2. Configure API Keys

```bash
# Copy the example env file
copy .env.example .env      # Windows
# cp .env.example .env      # macOS/Linux

# Edit .env and add your Binance Futures Testnet API keys
# Get keys at: https://testnet.binancefuture.com (look under "API Key" tab)
```

Your `.env` file should look like:
```ini
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
BINANCE_TESTNET_URL=https://testnet.binancefuture.com
LOG_LEVEL=DEBUG
```

### 3. Run

```bash
# Place a market order
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Place a limit order
python cli.py order --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 70000

# Place a stop-market order (bonus)
python cli.py order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.002 --stop-price 75000
```

---

## CLI Usage

### Place an Order

```bash
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

**Options:**
| Flag | Required | Description |
|------|----------|-------------|
| `--symbol`, `-s` | Yes | Trading pair (e.g., `BTCUSDT`, `ETHUSDT`) |
| `--side` | Yes | `BUY` or `SELL` |
| `--type`, `-t` | Yes | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity`, `-q` | Yes | Order quantity (e.g., `0.001`) |
| `--price`, `-p` | LIMIT only | Limit price |
| `--stop-price` | STOP_MARKET only | Stop trigger price |
| `--yes`, `-y` | No | Skip confirmation prompt |

### Check Account Balances

```bash
python cli.py account
```

**Sample Output:**
```
                Account Balances
+--------------------------------------------------+
| Asset |    Balance |  Available | Unrealized PnL  |
|-------+------------+------------+-----------------|
| BTC   |     0.0100 |     0.0100 |         +0.0000 |
| USDT  | 5,000.0000 | 5,000.0000 |         +0.0000 |
| USDC  | 5,000.0000 | 5,000.0000 |         +0.0000 |
+--------------------------------------------------+
```

### Get Current Price

```bash
python cli.py price --symbol BTCUSDT
```

### Cancel an Order

```bash
python cli.py cancel --symbol BTCUSDT --order-id 123456
```

---

## Web Dashboard (Bonus)

A lightweight Flask-based web UI for visual order placement.

```bash
python dashboard.py
# Open http://localhost:5000 in your browser
```

**Features:**
- Dark-themed trading interface
- Live BTC/USDT price ticker (auto-refreshes every 5s)
- Order form with Market / Limit / Stop-Market support
- Account balance display
- Real-time order result feedback

---

## Logging

Logs are written to two outputs simultaneously:

| Output | Level | Format | Purpose |
|--------|-------|--------|---------|
| **Console** | INFO | Colored via Rich | Quick visual feedback |
| **File** | DEBUG | Timestamped with context | Full audit trail |

Log files are stored in `logs/` with date-stamped names (e.g., `trading_bot_2026-05-01.log`).

**Sample log entries:**
```
2026-05-01 20:36:19 | INFO     | trading_bot | Placing MARKET order: BUY 0.001 BTCUSDT
2026-05-01 20:36:19 | DEBUG    | trading_bot | API call [place_order] attempt 1/3 params={'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.001}
2026-05-01 20:36:19 | DEBUG    | trading_bot | API response [place_order]: {'orderId': 13096819648, 'symbol': 'BTCUSDT', 'status': 'NEW', ...}
2026-05-01 20:36:19 | INFO     | trading_bot | MARKET order result: id=13096819648 status=NEW filled=0.0000
```

---

## Architecture

```
CLI / Dashboard (presentation layer)
        │
        ▼
   validators.py  ──→  Validate user input
        │
        ▼
    orders.py     ──→  Build OrderRequest, format OrderResponse
        │
        ▼
    client.py     ──→  Binance API wrapper (retry, logging, error mapping)
        │
        ▼
  python-binance  ──→  Binance Futures Testnet REST API
```

**Key design decisions:**
- **Separation of concerns:** CLI/Dashboard → Validation → Business Logic → API Client
- **Dataclasses** for type-safe order request/response objects
- **Custom exception hierarchy** for granular error handling
- **Retry with exponential backoff** for transient API failures
- **Config from .env** — no hardcoded credentials

---

## Error Handling

| Error Type | Example | Handling |
|-----------|---------|----------|
| `ValidationError` | Missing price for LIMIT | Clear message, exit before API call |
| `SymbolNotFoundError` | Invalid trading pair | Immediate failure, no retry |
| `InsufficientBalanceError` | Not enough margin | Immediate failure, no retry |
| `OrderPlacementError` | Min notional too small | Immediate failure with error code |
| `APIConnectionError` | Network timeout | Retry up to 3 times with backoff |

---

## Assumptions

1. **Testnet only** — this bot targets `https://testnet.binancefuture.com` and should not be used with real funds.
2. **USDT-M futures** — all symbols are assumed to be USDT-margined pairs.
3. **Single position mode** — the bot uses `BOTH` position side (default hedging mode not enabled).
4. **GTC time-in-force** — Limit orders default to Good-Till-Cancel.
5. **Python 3.10+** — uses `X | Y` union type syntax and modern dataclass features.

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `python-binance` | Binance API client library |
| `python-dotenv` | Load `.env` configuration |
| `rich` | Colored terminal output and tables |
| `flask` | Lightweight web dashboard |

---

## License

MIT
