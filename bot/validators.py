"""Order input validation.

Kept separate from both the CLI and the API client so the same rules can
be reused (or unit-tested) regardless of where the input came from.
"""

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP"}


class ValidationError(Exception):
    """Raised when user-supplied order parameters don't make sense."""


def validate_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol cannot be empty, e.g. BTCUSDT.")
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValidationError(
            f"'{symbol}' doesn't look like a valid symbol - it should only "
            "contain letters/numbers, e.g. BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    side = (side or "").strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be BUY or SELL, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = (order_type or "").strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError(f"Quantity must be greater than 0, got {quantity}.")
    return quantity


def validate_price(price, order_type: str):
    """Required for LIMIT/STOP orders; MARKET orders don't take a price."""
    if order_type == "MARKET":
        return None
    if price is None:
        raise ValidationError(f"--price is required for {order_type} orders.")
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"Price must be a number, got '{price}'.")
    if price <= 0:
        raise ValidationError(f"Price must be greater than 0, got {price}.")
    return price


def validate_stop_price(stop_price, order_type: str):
    """Only STOP (stop-limit) orders need a trigger price."""
    if order_type != "STOP":
        return None
    if stop_price is None:
        raise ValidationError("--stop-price is required for STOP orders.")
    try:
        stop_price = float(stop_price)
    except (TypeError, ValueError):
        raise ValidationError(f"Stop price must be a number, got '{stop_price}'.")
    if stop_price <= 0:
        raise ValidationError(f"Stop price must be greater than 0, got {stop_price}.")
    return stop_price


def validate_order(symbol, side, order_type, quantity, price=None, stop_price=None) -> dict:
    """Runs every field check and returns a normalized, ready-to-use dict.

    This is the single entry point the CLI calls - it either returns
    clean values or raises ValidationError with a message that's already
    friendly enough to print straight to the user.
    """
    order_type = validate_order_type(order_type)
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": order_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type),
        "stop_price": validate_stop_price(stop_price, order_type),
    }
