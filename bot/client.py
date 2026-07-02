"""Thin REST client for Binance USDT-M Futures.

Handles request signing and HTTP calls, and turns failures into one of
two clear exception types - so the rest of the codebase never has to
deal with raw `requests` exceptions or HMAC signatures directly.
"""

import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot")


class BinanceAPIError(Exception):
    """Binance rejected the request (bad symbol, insufficient balance, bad signature, etc.)."""

    def __init__(self, message: str, code: int = None, status_code: int = None):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class NetworkError(Exception):
    """The request never got a response at all (timeout, DNS failure, connection refused,
    or an IP that isn't on the API key's allowlist)."""


class BinanceFuturesClient:
    """Minimal signed REST client. Works against testnet or mainnet - only `base_url` changes."""

    def __init__(self, api_key: str, api_secret: str, base_url: str, timeout: int = 10, recv_window: int = 5000):
        if not api_key or not api_secret:
            raise ValueError("Both an API key and API secret are required.")
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.recv_window = recv_window

        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": api_key})

    def _sign(self, params: dict) -> dict:
        """Stamps the request with a timestamp and an HMAC-SHA256 signature,
        exactly as Binance requires for any private/authenticated endpoint.
        """
        signed = dict(params)
        signed["timestamp"] = int(time.time() * 1000)
        signed["recvWindow"] = self.recv_window

        query_string = urlencode(signed)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed["signature"] = signature
        return signed

    def _request(self, method: str, path: str, params: dict = None, signed: bool = True):
        params = params or {}
        url = f"{self.base_url}{path}"
        request_params = self._sign(params) if signed else params

        logger.info("Request  -> %s %s params=%s", method, url, request_params)

        try:
            response = self._session.request(method, url, params=request_params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on %s %s: %s", method, url, exc)
            raise NetworkError(f"Could not reach Binance ({exc.__class__.__name__}): {exc}") from exc

        logger.info("Response <- %s %s", response.status_code, response.text)

        try:
            payload = response.json()
        except ValueError:
            payload = None

        if not response.ok:
            code = payload.get("code") if isinstance(payload, dict) else None
            message = payload.get("msg") if isinstance(payload, dict) else response.text
            logger.error("Binance API error: status=%s code=%s msg=%s", response.status_code, code, message)
            raise BinanceAPIError(message or "Unknown Binance API error", code=code, status_code=response.status_code)

        return payload

    def ping(self):
        """Unsigned connectivity check - useful for diagnosing network/IP issues
        without needing a valid signature."""
        return self._request("GET", "/fapi/v1/ping", signed=False)

    def server_time(self):
        return self._request("GET", "/fapi/v1/time", signed=False)

    def place_order(self, **params):
        """Places an order. Expects params already built by bot/orders.py
        (symbol, side, type, quantity, price/stopPrice/timeInForce as needed)."""
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)
