#!/usr/bin/env python3
"""Command-line entry point for the trading bot.

Examples:
    python cli.py --check
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
    python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.01 --price 59000 --stop-price 59500
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceAPIError, BinanceFuturesClient, NetworkError
from bot.logging_config import setup_logging
from bot.orders import build_order_params, format_order_response
from bot.validators import ValidationError, validate_order


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place Market, Limit, or Stop-Limit orders on Binance Futures Testnet."
    )
    parser.add_argument("--symbol", help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", help="BUY or SELL")
    parser.add_argument("--type", dest="order_type", choices=["MARKET", "LIMIT", "STOP"], help="Order type")
    parser.add_argument("--quantity", help="Order quantity")
    parser.add_argument("--price", help="Limit price (required for LIMIT and STOP)")
    parser.add_argument("--stop-price", dest="stop_price", help="Trigger price (required for STOP)")
    parser.add_argument(
        "--check", action="store_true", help="Only test connectivity to Binance testnet, then exit"
    )
    return parser


def print_summary(order: dict) -> None:
    print("\nOrder Request Summary")
    print("-" * 40)
    for key in ("symbol", "side", "order_type", "quantity", "price", "stop_price"):
        value = order.get(key)
        if value is not None:
            print(f"  {key:<12}: {value}")
    print("-" * 40)


def print_result(result: dict) -> None:
    print("\nOrder Response")
    print("-" * 40)
    for key, value in result.items():
        print(f"  {key:<12}: {value}")
    print("-" * 40)


def main(argv=None) -> int:
    logger = setup_logging()
    load_dotenv()

    parser = build_arg_parser()
    args = parser.parse_args(argv)

    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")

    try:
        client = BinanceFuturesClient(api_key, api_secret, base_url)
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        print("Copy .env.example to .env and fill in your testnet API key/secret.")
        return 1

    if args.check:
        try:
            client.ping()
            server_time = client.server_time()
            print(f"Connected to {base_url} - server time: {server_time['serverTime']}")
            return 0
        except (NetworkError, BinanceAPIError) as exc:
            logger.error("Connectivity check failed: %s", exc)
            print(f"Connectivity check failed: {exc}")
            return 1

    if not all([args.symbol, args.side, args.order_type, args.quantity]):
        parser.error("--symbol, --side, --type, and --quantity are required (unless using --check).")

    try:
        order = validate_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.warning("Rejected invalid input: %s", exc)
        print(f"Invalid input: {exc}")
        return 1

    print_summary(order)
    params = build_order_params(order)

    try:
        response = client.place_order(**params)
    except BinanceAPIError as exc:
        logger.error("Order rejected by Binance: %s", exc)
        print(f"\nOrder FAILED - Binance rejected the request: {exc}")
        return 1
    except NetworkError as exc:
        logger.error("Order failed due to a network problem: %s", exc)
        print(f"\nOrder FAILED - network problem: {exc}")
        return 1

    result = format_order_response(response)
    print_result(result)
    print(f"\nOrder placed successfully. Status: {result['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
