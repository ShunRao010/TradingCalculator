"""Calculate position size and estimated margin for a USDT-margined linear perpetual."""

import argparse
from decimal import Decimal, InvalidOperation

from risk_budget import calculate_risk_budget
from stop_distance import calculate_stop_distance


def calculate_position_size(
    initial_balance: Decimal,
    entry_price: Decimal,
    stop_price: Decimal,
    risk_percent: Decimal = Decimal("0.3"),
) -> Decimal:
    """Return the theoretical quantity in base asset units, before trading costs."""
    risk_budget = calculate_risk_budget(initial_balance, risk_percent)
    stop_distance = calculate_stop_distance(entry_price, stop_price)
    return risk_budget / stop_distance


def calculate_required_margin(
    position_quantity: Decimal, entry_price: Decimal, leverage: Decimal
) -> Decimal:
    """Return the entry notional divided by leverage, in USDT."""
    if not position_quantity.is_finite() or position_quantity <= 0:
        raise ValueError("Position quantity must be positive and finite.")
    if not entry_price.is_finite() or entry_price <= 0:
        raise ValueError("Entry price must be positive and finite.")
    if not leverage.is_finite() or leverage < 1:
        raise ValueError("Leverage must be finite and at least 1.")
    return position_quantity * entry_price / leverage


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initial-balance", required=True, type=Decimal, help="USDT")
    parser.add_argument("--entry-price", required=True, type=Decimal, help="USDT")
    parser.add_argument("--stop-price", required=True, type=Decimal, help="USDT")
    parser.add_argument("--risk-percent", default="0.3", help="Percent (default: 0.3)")
    parser.add_argument("--leverage", type=Decimal, help="Leverage multiplier, e.g. 5")
    try:
        args = parser.parse_args()
        quantity = calculate_position_size(
            args.initial_balance,
            args.entry_price,
            args.stop_price,
            Decimal(args.risk_percent),
        )
        if args.leverage is not None:
            margin = calculate_required_margin(quantity, args.entry_price, args.leverage)
    except InvalidOperation:
        parser.error("Inputs must be valid decimals.")
    except ValueError as error:
        parser.error(str(error))

    print(f"Theoretical position size: {quantity:f} base units")
    if args.leverage is not None:
        print(f"Estimated order margin: {margin:f} USDT")


if __name__ == "__main__":
    main()
