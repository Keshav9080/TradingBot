"""Turns validated order input into the exact params Binance expects,
and turns Binance's response back into a short summary worth printing.
"""


def build_market_order(symbol: str, side: str, quantity: float) -> dict:
    return {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }


def build_limit_order(symbol: str, side: str, quantity: float, price: float, time_in_force: str = "GTC") -> dict:
    return {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": time_in_force,
    }


def build_stop_limit_order(
    symbol: str, side: str, quantity: float, price: float, stop_price: float, time_in_force: str = "GTC"
) -> dict:
    """Binance futures models a stop-limit order as type=STOP: `stopPrice` is the
    trigger, `price` is the limit price the order becomes once triggered."""
    return {
        "symbol": symbol,
        "side": side,
        "type": "STOP",
        "quantity": quantity,
        "price": price,
        "stopPrice": stop_price,
        "timeInForce": time_in_force,
    }


def build_order_params(order: dict) -> dict:
    """Dispatches to the right builder above based on order["order_type"],
    where `order` is the dict returned by bot.validators.validate_order.
    """
    order_type = order["order_type"]

    if order_type == "MARKET":
        return build_market_order(order["symbol"], order["side"], order["quantity"])

    if order_type == "LIMIT":
        return build_limit_order(order["symbol"], order["side"], order["quantity"], order["price"])

    if order_type == "STOP":
        return build_stop_limit_order(
            order["symbol"], order["side"], order["quantity"], order["price"], order["stop_price"]
        )

    raise ValueError(f"Unsupported order type: {order_type}")


def format_order_response(response: dict) -> dict:
    """Pulls out the handful of fields worth showing a user - Binance's raw
    response has extra bookkeeping fields (fills, clientOrderId, etc.) we
    don't need to clutter the CLI output with.
    """
    return {
        "orderId": response.get("orderId"),
        "symbol": response.get("symbol"),
        "side": response.get("side"),
        "type": response.get("type"),
        "status": response.get("status"),
        "executedQty": response.get("executedQty"),
        "avgPrice": response.get("avgPrice"),
    }
