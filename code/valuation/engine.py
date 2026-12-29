"""Value one company from its latest free cash flow.

`value_company` is the public entry point. The math never calls a model.
Revenue and margin are reported beside the result and are not inputs to it.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from .dcf import discounted_cash_flow, upside_pct
from .edgar import fetch_fundamentals
from .market import fetch_price

DEFAULTS = {
    "growth_rate": 0.05,
    "years": 5,
    "discount_rate": 0.09,
    "terminal_growth": 0.025,
}

METHOD = (
    "Single-stage free-cash-flow DCF. Trailing-twelve-month free cash flow "
    "(cash from operations minus capital spending) is grown at one rate for "
    "the explicit years, a Gordon growth terminal value is added, and the "
    "cash flows are discounted at the discount rate. Equity value is "
    "enterprise value minus net debt. Revenue and margin are disclosed and "
    "are not used in the math."
)

# Most of the value sitting in the perpetuity means the terminal assumptions dominate.
TERMINAL_SHARE_LIMIT = 0.60


def value_company(
    ticker: str,
    *,
    growth_rate: float = DEFAULTS["growth_rate"],
    years: int = DEFAULTS["years"],
    discount_rate: float = DEFAULTS["discount_rate"],
    terminal_growth: float = DEFAULTS["terminal_growth"],
    fundamentals_fetcher: Callable[[str], dict] | None = None,
    price_fetcher: Callable[[str], dict] | None = None,
) -> dict:
    """Value `ticker` and return the contract described in the folder README.

    Extra fetchers exist so tests can pass fixed filings and prices. A normal
    call leaves them unset and reads SEC EDGAR and yfinance.
    """
    symbol = (ticker or "").strip().upper()
    assumptions = {
        "growth_rate": growth_rate,
        "years": years,
        "discount_rate": discount_rate,
        "terminal_growth": terminal_growth,
    }
    problem = _assumption_problem(symbol, assumptions)
    if problem:
        return _failure(symbol, assumptions, problem)

    load_facts = fundamentals_fetcher or fetch_fundamentals
    load_price = price_fetcher or fetch_price
    fundamentals = load_facts(symbol)
    if not isinstance(fundamentals, dict):
        return _failure(symbol, assumptions, "Fundamentals did not come back as a result.")
    if not fundamentals.get("ok"):
        failure = _failure(
            symbol,
            assumptions,
            fundamentals.get("error") or f"Fundamentals for {symbol} were incomplete.",
        )
        failure["company_name"] = fundamentals.get("company_name")
        failure["warnings"] = list(fundamentals.get("warnings") or [])
        failure["inputs"] = _inputs_from(fundamentals, None)
        return failure

    price = load_price(symbol)
    if not isinstance(price, dict):
        price = {"error": f"No market price was returned for {symbol}."}

    try:
        valued = discounted_cash_flow(
            fundamentals["free_cash_flow"]["value"],
            growth_rate=growth_rate,
            years=years,
            discount_rate=discount_rate,
            terminal_growth=terminal_growth,
            net_debt=fundamentals["net_debt"]["value"],
            shares=fundamentals["shares_outstanding"]["value"],
        )
    except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        return _failure(symbol, assumptions, str(exc) or "The valuation inputs could not be used.")

    result = {
        "ticker": symbol,
        "company_name": fundamentals.get("company_name") or "",
        "cik": fundamentals.get("cik"),
        "ok": True,
        "error": None,
        "warnings": list(fundamentals.get("warnings") or []),
        "method": METHOD,
        "assumptions": assumptions,
        "inputs": _inputs_from(fundamentals, price if "value" in price else None),
        "projection": valued["projection"],
        "terminal_value": valued["terminal_value"],
        "terminal_value_present_value": valued["terminal_value_present_value"],
        "enterprise_value": valued["enterprise_value"],
        "equity_value": valued["equity_value"],
        "result": {
            "intrinsic_value_per_share": valued["intrinsic_value_per_share"],
            "market_price": price.get("value"),
            "market_price_as_of": price.get("as_of"),
            "upside_pct": None,
            "terminal_value_share_of_ev": valued["terminal_value_share_of_ev"],
        },
    }
    share = valued["terminal_value_share_of_ev"]
    if share is not None and share > TERMINAL_SHARE_LIMIT:
        result["warnings"].append(
            "The terminal value is "
            f"{share * 100:.0f}% of enterprise value. Above 60%, most of the value "
            "is in the perpetuity, so the result is sensitive to the terminal growth rate "
            "and the discount rate."
        )
    if price.get("error") or price.get("value") is None:
        result["ok"] = False
        result["error"] = price.get("error") or f"No market price was found for {symbol}."
        return result
    try:
        result["result"]["upside_pct"] = upside_pct(valued["intrinsic_value_per_share"], price["value"])
    except ValueError as exc:
        result["ok"] = False
        result["error"] = str(exc)
    return result


def format_result(result: dict) -> str:
    """Plain-English summary of one valuation result."""
    symbol = result.get("ticker") or ""
    name = result.get("company_name") or symbol
    if not result.get("ok"):
        lines = [f"{name} ({symbol})".strip(), result.get("error") or "Valuation failed."]
        partial = (result.get("result") or {}).get("intrinsic_value_per_share")
        if partial is not None:
            lines.append(f"Intrinsic value before the missing piece: {_usd_share(partial)} per share.")
        for warning in result.get("warnings") or []:
            lines.append(f"Note: {warning}")
        return "\n".join(lines)

    assumptions = result["assumptions"]
    numbers = result["result"]
    fcf = result["inputs"]["free_cash_flow"]
    net_debt = result["inputs"]["net_debt"]
    shares = result["inputs"]["shares_outstanding"]
    cash_flow_label = (
        "Trailing twelve-month free cash flow"
        if fcf.get("basis") == "trailing_twelve_months"
        else "Free cash flow"
    )
    lines = [
        f"{name} ({symbol})",
        f"Intrinsic value: {_usd_share(numbers['intrinsic_value_per_share'])} per share",
        (
            f"Market price: {_usd_share(numbers['market_price'])} "
            f"(close on {numbers.get('market_price_as_of') or 'unknown date'})"
        ),
        f"Upside: {numbers['upside_pct']:+.1f}%",
        (
            "Assumptions: grow free cash flow "
            f"{assumptions['growth_rate'] * 100:.1f}% a year for {assumptions['years']} years, "
            f"discount at {assumptions['discount_rate'] * 100:.1f}%, "
            f"terminal growth {assumptions['terminal_growth'] * 100:.1f}%."
        ),
        f"{cash_flow_label}: {_usd(fcf['value'])} as of {fcf['as_of']}.",
        f"Net debt: {_usd(net_debt['value'])} as of {net_debt['as_of']}.",
        _share_line(shares),
    ]
    share = numbers.get("terminal_value_share_of_ev")
    if share is not None:
        lines.append(f"Terminal value: {share * 100:.0f}% of enterprise value.")
    for warning in result.get("warnings") or []:
        lines.append(f"Note: {warning}")
    return "\n".join(lines)


def _inputs_from(fundamentals: dict, price: dict | None) -> dict:
    return {
        "revenue": fundamentals.get("revenue"),
        "margin": fundamentals.get("margin"),
        "free_cash_flow": fundamentals.get("free_cash_flow"),
        "shares_outstanding": fundamentals.get("shares_outstanding"),
        "net_debt": fundamentals.get("net_debt"),
        "market_price": price,
    }


def _failure(ticker: str, assumptions: dict, error: str) -> dict:
    return {
        "ticker": ticker,
        "company_name": None,
        "cik": None,
        "ok": False,
        "error": error,
        "warnings": [],
        "method": METHOD,
        "assumptions": assumptions,
        "inputs": None,
        "projection": None,
        "terminal_value": None,
        "terminal_value_present_value": None,
        "enterprise_value": None,
        "equity_value": None,
        "result": None,
    }


def _assumption_problem(ticker: str, assumptions: dict) -> str | None:
    if not ticker:
        return "A ticker is required."
    growth = assumptions["growth_rate"]
    years = assumptions["years"]
    discount = assumptions["discount_rate"]
    terminal = assumptions["terminal_growth"]
    if isinstance(years, bool) or not isinstance(years, int) or not 1 <= years <= 100:
        return "Years must be a whole number from 1 to 100."
    for label, value in (
        ("growth rate", growth),
        ("discount rate", discount),
        ("terminal growth", terminal),
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return f"The {label} must be a finite number."
    if discount <= terminal:
        return "The discount rate must be greater than the terminal growth rate."
    if discount <= -1:
        return "The discount rate must be greater than -100%."
    return None


def _share_line(shares: dict) -> str:
    used = shares.get("used")
    count = f"{shares['value']:,.0f}"
    if used:
        return f"Shares: {count}. {used}"
    return f"Shares: {count} as of {shares.get('as_of')}."


def _usd(value: float) -> str:
    sign = "-" if value < 0 else ""
    amount = abs(value)
    if amount >= 1_000_000_000_000:
        return f"{sign}${amount / 1_000_000_000_000:.2f} trillion"
    if amount >= 1_000_000_000:
        return f"{sign}${amount / 1_000_000_000:.2f} billion"
    if amount >= 1_000_000:
        return f"{sign}${amount / 1_000_000:.2f} million"
    return f"{sign}${amount:,.2f}"


def _usd_share(value: float) -> str:
    return f"${value:,.2f}"
