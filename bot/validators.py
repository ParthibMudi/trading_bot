"""Input validation helpers for the trading bot CLI."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}  # STOP = Stop-Limit (bonus)


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


def validate_symbol(symbol: str) -> str:
    s = symbol.strip().upper()
    if not s.isalnum():
        raise ValidationError(f"Symbol must be alphanumeric, got: '{symbol}'")
    if len(s) < 3 or len(s) > 20:
        raise ValidationError(f"Symbol length out of range (3-20 chars): '{symbol}'")
    return s


def validate_side(side: str) -> str:
    s = side.strip().upper()
    if s not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {VALID_SIDES}, got: '{side}'")
    return s


def validate_order_type(order_type: str) -> str:
    t = order_type.strip().upper()
    if t not in VALID_ORDER_TYPES:
        raise ValidationError(f"Order type must be one of {VALID_ORDER_TYPES}, got: '{order_type}'")
    return t


def validate_quantity(quantity: str) -> Decimal:
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValidationError(f"Quantity must be a positive number, got: '{quantity}'")
    if qty <= 0:
        raise ValidationError(f"Quantity must be > 0, got: {qty}")
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[Decimal]:
    if order_type in ("LIMIT", "STOP"):
        if price is None:
            raise ValidationError(f"Price is required for {order_type} orders.")
        try:
            p = Decimal(str(price))
        except InvalidOperation:
            raise ValidationError(f"Price must be a positive number, got: '{price}'")
        if p <= 0:
            raise ValidationError(f"Price must be > 0, got: {p}")
        return p
    return None


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[Decimal]:
    if order_type == "STOP":
        if stop_price is None:
            raise ValidationError("Stop price is required for STOP (Stop-Limit) orders.")
        try:
            sp = Decimal(str(stop_price))
        except InvalidOperation:
            raise ValidationError(f"Stop price must be a positive number, got: '{stop_price}'")
        if sp <= 0:
            raise ValidationError(f"Stop price must be > 0, got: {sp}")
        return sp
    return None
