"""Order placement logic — sits between the client and the CLI."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logging
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
    ValidationError,
)

logger = setup_logging()


class OrderResult:
    """Lightweight DTO wrapping a Binance order response."""

    def __init__(self, raw: Dict[str, Any]) -> None:
        self.raw = raw
        self.order_id: int = raw.get("orderId", 0)
        self.symbol: str = raw.get("symbol", "")
        self.status: str = raw.get("status", "")
        self.side: str = raw.get("side", "")
        self.order_type: str = raw.get("type", "")
        self.orig_qty: str = raw.get("origQty", "")
        self.executed_qty: str = raw.get("executedQty", "")
        self.avg_price: str = raw.get("avgPrice", "")
        self.price: str = raw.get("price", "")
        self.client_order_id: str = raw.get("clientOrderId", "")

    def display(self) -> str:
        lines = [
            "=" * 54,
            "           ORDER CONFIRMATION",
            "=" * 54,
            f"  Order ID       : {self.order_id}",
            f"  Symbol         : {self.symbol}",
            f"  Side           : {self.side}",
            f"  Type           : {self.order_type}",
            f"  Status         : {self.status}",
            f"  Orig Qty       : {self.orig_qty}",
            f"  Executed Qty   : {self.executed_qty}",
            f"  Avg Fill Price : {self.avg_price}",
            f"  Limit Price    : {self.price}",
            "=" * 54,
        ]
        return "\n".join(lines)


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> OrderResult:
    """Validate inputs then delegate to the client layer."""

    # --- Validate ---
    try:
        v_symbol = validate_symbol(symbol)
        v_side = validate_side(side)
        v_type = validate_order_type(order_type)
        v_qty = validate_quantity(quantity)
        v_price = validate_price(price, v_type)
        v_stop = validate_stop_price(stop_price, v_type)
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        raise

    # --- Summary ---
    print("\n" + "=" * 54)
    print("           ORDER REQUEST SUMMARY")
    print("=" * 54)
    print(f"  Symbol     : {v_symbol}")
    print(f"  Side       : {v_side}")
    print(f"  Type       : {v_type}")
    print(f"  Quantity   : {v_qty}")
    if v_price:
        print(f"  Price      : {v_price}")
    if v_stop:
        print(f"  Stop Price : {v_stop}")
    print("=" * 54)

    # --- Place ---
    try:
        raw = client.place_order(
            symbol=v_symbol,
            side=v_side,
            order_type=v_type,
            quantity=v_qty,
            price=v_price,
            stop_price=v_stop,
        )
    except BinanceAPIError as exc:
        print(f"\n❌  ORDER FAILED — Binance API Error [{exc.code}]: {exc.message}")
        raise
    except Exception as exc:
        print(f"\n❌  ORDER FAILED — {type(exc).__name__}: {exc}")
        raise

    result = OrderResult(raw)
    print("\n✅  ORDER PLACED SUCCESSFULLY")
    print(result.display())
    return result
