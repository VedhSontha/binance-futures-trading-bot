#!/usr/bin/env python3
"""
Lightweight web dashboard for the Binance Futures Testnet Trading Bot.
Provides a visual interface for placing orders and viewing account info.

Usage:
    python dashboard.py
    Then open http://localhost:5000 in your browser.
"""

import json
import logging

from flask import Flask, jsonify, render_template, request

from bot.client import BinanceClient
from bot.exceptions import TradingBotError, ValidationError
from bot.logging_config import setup_logging
from bot.orders import OrderRequest, execute_order, OrderResponse
from bot.validators import validate_all

# Setup
logger = setup_logging()
app = Flask(__name__)

# Initialize client once
_client = None


def get_client() -> BinanceClient:
    """Lazy-initialize the Binance client."""
    global _client
    if _client is None:
        _client = BinanceClient()
    return _client


# ─── Routes ───────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the dashboard page."""
    return render_template("index.html")


@app.route("/api/price/<symbol>")
def api_price(symbol: str):
    """Get current price for a symbol."""
    try:
        client = get_client()
        ticker = client.get_ticker_price(symbol.upper())
        return jsonify({"success": True, "data": ticker})
    except TradingBotError as e:
        return jsonify({"success": False, "error": e.message}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/account")
def api_account():
    """Get account balances."""
    try:
        client = get_client()
        balances = client.get_account_balance()
        active = [
            b for b in balances
            if float(b.get("balance", 0)) > 0
        ]
        return jsonify({"success": True, "data": active})
    except TradingBotError as e:
        return jsonify({"success": False, "error": e.message}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/order", methods=["POST"])
def api_order():
    """Place an order via the API."""
    try:
        data = request.json
        
        # Validate
        validated = validate_all(
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=data.get("order_type", ""),
            quantity=data.get("quantity", 0),
            price=data.get("price"),
            stop_price=data.get("stop_price"),
        )
        
        # Execute
        client = get_client()
        req = OrderRequest(**validated)
        response = execute_order(client, req)
        
        return jsonify({
            "success": True,
            "data": {
                "order_id": response.order_id,
                "symbol": response.symbol,
                "side": response.side,
                "type": response.order_type,
                "status": response.status,
                "orig_qty": response.orig_qty,
                "executed_qty": response.executed_qty,
                "avg_price": response.avg_price,
                "price": response.price,
            },
        })
    
    except ValidationError as e:
        return jsonify({"success": False, "error": e.message}), 422
    except TradingBotError as e:
        return jsonify({"success": False, "error": e.message}), 400
    except Exception as e:
        logger.exception(f"Dashboard order error: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/orders/<symbol>")
def api_open_orders(symbol: str):
    """Get open orders for a symbol."""
    try:
        client = get_client()
        orders = client.get_open_orders(symbol.upper())
        return jsonify({"success": True, "data": orders})
    except TradingBotError as e:
        return jsonify({"success": False, "error": e.message}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ─── Main ─────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🌐 Starting Trading Bot Dashboard...")
    print("   Open http://localhost:5000 in your browser\n")
    app.run(debug=True, port=5000)
