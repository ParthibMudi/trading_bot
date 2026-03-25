"""Low-level Binance Futures Testnet REST client."""

from __future__ import annotations

import hashlib
import hmac
import time
from decimal import Decimal
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import httpx

from .logging_config import setup_logging

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000

logger = setup_logging()


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error [{code}]: {message}")


class BinanceClient:
    """Thin wrapper around the Binance USDT-M Futures Testnet REST API."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self._http = httpx.Client(
            base_url=self.base_url,
            headers={
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=10.0,
        )
        logger.debug("BinanceClient initialised. Base URL: %s", self.base_url)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    @staticmethod
    def _timestamp() -> int:
        return int(time.time() * 1000)

    def _handle_response(self, response: httpx.Response) -> Dict[str, Any]:
        logger.debug("HTTP %s %s → %d", response.request.method, response.request.url, response.status_code)
        try:
            data = response.json()
        except Exception:
            response.raise_for_status()
            raise

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance error envelope: {"code": -XXXX, "msg": "..."}
            logger.error("Binance API error: code=%s msg=%s", data.get("code"), data.get("msg"))
            raise BinanceAPIError(code=data["code"], message=data.get("msg", "Unknown error"))

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        resp = self._http.get("/fapi/v1/time")
        data = self._handle_response(resp)
        return data["serverTime"]

    def get_exchange_info(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        params: Dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol
        resp = self._http.get("/fapi/v1/exchangeInfo", params=params)
        return self._handle_response(resp)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """Place a new order. Returns the raw API response dict."""

        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
            "timestamp": self._timestamp(),
            "recvWindow": RECV_WINDOW,
        }

        if order_type == "LIMIT":
            params["timeInForce"] = time_in_force
            params["price"] = str(price)

        if order_type == "STOP":
            # Stop-Limit on Futures uses type=STOP, needs price + stopPrice
            params["timeInForce"] = time_in_force
            params["price"] = str(price)
            params["stopPrice"] = str(stop_price)

        if order_type == "STOP_MARKET":
            params["stopPrice"] = str(stop_price)

        self._sign(params)

        logger.info(
            "Placing order → symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol, side, order_type, quantity, price, stop_price,
        )
        logger.debug("Request params (before signature): %s", {k: v for k, v in params.items() if k != "signature"})

        try:
            resp = self._http.post("/fapi/v1/order", data=params)
            result = self._handle_response(resp)
        except BinanceAPIError:
            raise
        except httpx.TimeoutException as exc:
            logger.error("Request timed out: %s", exc)
            raise
        except httpx.RequestError as exc:
            logger.error("Network error: %s", exc)
            raise

        logger.info(
            "Order placed ✓ orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.get("orderId"),
            result.get("status"),
            result.get("executedQty"),
            result.get("avgPrice"),
        )
        logger.debug("Full response: %s", result)
        return result

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "BinanceClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
