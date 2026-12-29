"""Command line: python -m valuation MSFT --json"""

from __future__ import annotations

import argparse
import json
import sys

from .engine import DEFAULTS, format_result, value_company
from .scenarios import format_scenarios, load_scenario_file, placeholder_scenarios, value_scenarios


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Value one company from its latest free cash flow. "
            "Growth, years, the discount rate, and terminal growth are assumptions you set. "
            "Add --scenarios for bear, base, and bull cases."
        )
    )
    parser.add_argument("ticker", help="US ticker, for example MSFT")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the full result as JSON.",
    )
    parser.add_argument(
        "--growth-rate",
        type=float,
        default=None,
        help=f"Annual free-cash-flow growth. Default {DEFAULTS['growth_rate'] * 100:.0f}%%. This is not a forecast.",
    )
    parser.add_argument(
        "--years",
        type=int,
        default=None,
        help=f"Explicit forecast years. Default {DEFAULTS['years']}.",
    )
    parser.add_argument(
        "--discount-rate",
        type=float,
        default=None,
        help=f"Discount rate. Default {DEFAULTS['discount_rate'] * 100:.0f}%%.",
    )
    parser.add_argument(
        "--terminal-growth",
        type=float,
        default=None,
        help=f"Growth after the explicit years. Default {DEFAULTS['terminal_growth'] * 100:.1f}%%.",
    )
    parser.add_argument(
        "--scenarios",
        nargs="?",
        const="",
        default=None,
        metavar="FILE",
        help=(
            "Value bear, base, and bull cases. "
            "With no file, the three cases are placeholders shifted from the base growth and discount rate. "
            "With a JSON or YAML file, use the cases in that file. "
            "Omit this flag for the single-case valuation."
        ),
    )
    args = parser.parse_args(argv)

    assumptions = {}
    if args.growth_rate is not None:
        assumptions["growth_rate"] = args.growth_rate
    if args.years is not None:
        assumptions["years"] = args.years
    if args.discount_rate is not None:
        assumptions["discount_rate"] = args.discount_rate
    if args.terminal_growth is not None:
        assumptions["terminal_growth"] = args.terminal_growth

    if args.scenarios is None:
        result = value_company(args.ticker, **assumptions)
        text = format_result(result)
    else:
        if args.scenarios and assumptions:
            print(
                "The scenario file sets the assumptions. "
                "Leave off the growth, years, discount, and terminal flags, or omit the file to use placeholders.",
                file=sys.stderr,
            )
            return 1
        try:
            if args.scenarios:
                loaded = load_scenario_file(args.scenarios)
                result = value_scenarios(
                    args.ticker,
                    scenarios=loaded["scenarios"],
                    weights=loaded["weights"],
                )
            else:
                result = value_scenarios(
                    args.ticker,
                    scenarios=placeholder_scenarios(**assumptions),
                    placeholders=True,
                )
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        text = format_scenarios(result)

    if args.json:
        json.dump(result, sys.stdout, indent=2, allow_nan=False)
        sys.stdout.write("\n")
    else:
        print(text)
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
