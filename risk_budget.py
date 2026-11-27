"""Calculate the per-trade risk budget from a fixed initial balance."""

import argparse
from decimal import Decimal, InvalidOperation


def calculate_risk_budget(
    initial_balance: Decimal, risk_percent: Decimal = Decimal("0.3")
) -> Decimal:
    """Return the risk budget in the same currency as the initial balance."""
    if not initial_balance.is_finite() or initial_balance <= 0:
        raise ValueError("Initial balance must be positive and finite.")
    if not risk_percent.is_finite() or not 0 < risk_percent <= 100:
        raise ValueError("Risk percent must be greater than 0 and at most 100.")
    return initial_balance * (risk_percent / 100)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initial-balance", required=True, help="Fixed balance")
    parser.add_argument("--risk-percent", default="0.3", help="Percent (default: 0.3)")
    args = parser.parse_args()

    try:
        budget = calculate_risk_budget(
            Decimal(args.initial_balance), Decimal(args.risk_percent)
        )
    except InvalidOperation:
        parser.error("Initial balance and risk percent must be valid decimals.")
    except ValueError as error:
        parser.error(str(error))

    print(f"Risk budget: {budget:f}")


if __name__ == "__main__":
    main()
