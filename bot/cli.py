#!/usr/bin/env python3
"""CLI entry point for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python -m bot.cli --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

# Stop-Limit BUY (bonus)
python -m bot.cli --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 68000 --stop-price 67500
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logging
from .orders import place_order
from .validators import ValidationError

load_dotenv()
logger = setup_logging()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Market order:
    python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  Limit order:
    python -m bot.cli --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3500

  Stop-Limit order (bonus):
    python -m bot.cli --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 68000 --stop-price 67500
        """,
    )

    parser.add_argument(
        "--symbol", required=True,
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "STOP", "STOP_MARKET"],
        help="Order type",
    )
    parser.add_argument(
        "--quantity", required=True,
        help="Order quantity",
    )
    parser.add_argument(
        "--price", default=None,
        help="Limit price (required for LIMIT and STOP orders)",
    )
    parser.add_argument(
        "--stop-price", dest="stop_price", default=None,
        help="Stop trigger price (required for STOP / STOP_MARKET orders)",
    )
    parser.add_argument(
        "--api-key", default=None,
        help="Binance API key (overrides BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret", default=None,
        help="Binance API secret (overrides BINANCE_API_SECRET env var)",
    )
    parser.add_argument(
        "--log-level", default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    return parser


def get_credentials(args: argparse.Namespace) -> tuple[str, str]:
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")

    if not api_key:
        print("❌  Missing API key. Set BINANCE_API_KEY env var or pass --api-key.")
        sys.exit(1)
    if not api_secret:
        print("❌  Missing API secret. Set BINANCE_API_SECRET env var or pass --api-secret.")
        sys.exit(1)

    return api_key, api_secret


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Re-init logger with requested level
    setup_logging(args.log_level)
    logger.debug("CLI args: %s", vars(args))

    api_key, api_secret = get_credentials(args)

    with BinanceClient(api_key=api_key, api_secret=api_secret) as client:
        try:
            place_order(
                client=client,
                symbol=args.symbol,
                side=args.side,
                order_type=args.order_type,
                quantity=args.quantity,
                price=args.price,
                stop_price=args.stop_price,
            )
        except ValidationError as exc:
            print(f"\n❌  Validation error: {exc}")
            sys.exit(2)
        except BinanceAPIError as exc:
            logger.error("API error during order placement: %s", exc)
            sys.exit(3)
        except KeyboardInterrupt:
            print("\nAborted by user.")
            sys.exit(0)
        except Exception as exc:
            logger.exception("Unexpected error: %s", exc)
            sys.exit(4)


if __name__ == "__main__":
    main()
