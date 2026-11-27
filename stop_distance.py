"""Calculate stop distance from entry and stop prices."""

from decimal import Decimal


def calculate_stop_distance(entry_price: Decimal, stop_price: Decimal) -> Decimal:
    """Return the absolute price difference per unit."""
    if not entry_price.is_finite() or entry_price <= 0:
        raise ValueError("Entry price must be positive and finite.")
    if not stop_price.is_finite() or stop_price <= 0:
        raise ValueError("Stop price must be positive and finite.")
    if entry_price == stop_price:
        raise ValueError("Stop price must differ from entry price.")
    return abs(entry_price - stop_price)
