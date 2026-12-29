"""Bear, base, and bull cases on one shared set of filings.

Each case has its own growth path, discount rate, terminal growth, and years.
The filings are read once. The math never calls a model.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from .dcf import (
    discount_cash_flows,
    project_fading_fcf,
    project_fcf,
    project_margin_fcf,
    upside_pct,
)
from .edgar import fetch_fundamentals
from .engine import DEFAULTS, TERMINAL_SHARE_LIMIT
from .market import fetch_price

# Placeholder bear and bull cases move the base assumptions by these amounts.
GROWTH_SHIFT = 0.05
DISCOUNT_SHIFT = 0.02

METHOD = (
    "Scenario free-cash-flow DCF. Each case either grows trailing free cash "
    "flow (at one rate, or fading from a near-term rate to a later rate) or "
    "applies a free-cash-flow margin path to revenue grown from the latest "
    "annual revenue. A Gordon growth terminal value is added and the cash "
    "flows are discounted at that case's discount rate. Equity value is "
    "enterprise value minus net debt. Weights, when given, blend the per-share values."
)

_GROWTH_KEYS = ("growth_rate", "fade_growth")
_MARGIN_KEYS = ("revenue_growth", "start_margin", "end_margin")
_SHARED_KEYS = ("years", "discount_rate", "terminal_growth")
_ALLOWED_KEYS = _GROWTH_KEYS + _MARGIN_KEYS + _SHARED_KEYS


def placeholder_scenarios(
    *,
    growth_rate: float = DEFAULTS["growth_rate"],
    years: int = DEFAULTS["years"],
    discount_rate: float = DEFAULTS["discount_rate"],
    terminal_growth: float = DEFAULTS["terminal_growth"],
) -> dict:
    """Bear, base, and bull built by shifting one base growth and discount rate.

    These are placeholders so a call can run. They are not a forecast.
    """
    shared = {"years": years, "terminal_growth": terminal_growth}
    return {
        "bear": {
            "growth_rate": growth_rate - GROWTH_SHIFT,
            "discount_rate": discount_rate + DISCOUNT_SHIFT,
            **shared,
        },
        "base": {
            "growth_rate": growth_rate,
            "discount_rate": discount_rate,
            **shared,
        },
        "bull": {
            "growth_rate": growth_rate + GROWTH_SHIFT,
            "discount_rate": discount_rate - DISCOUNT_SHIFT,
            **shared,
        },
    }


def value_scenarios(
    ticker: str,
    *,
    scenarios: dict | None = None,
    weights: dict | None = None,
    placeholders: bool = False,
    fundamentals_fetcher: Callable[[str], dict] | None = None,
    price_fetcher: Callable[[str], dict] | None = None,
) -> dict:
    """Value each scenario for `ticker`.

    Omit `scenarios` to use placeholder bear, base, and bull cases derived from
    the single-case defaults. Pass `weights` as a name-to-weight map to also
    get a probability-weighted value per share. Weights do not have to sum to
    1; they are scaled so that they do. A normal call leaves the fetchers
    unset and reads SEC EDGAR and yfinance.
    """
    symbol = (ticker or "").strip().upper()
    using_placeholders = scenarios is None or placeholders
    if scenarios is None:
        scenarios = placeholder_scenarios()
    if not symbol:
        return _failure("A ticker is required.")
    if not isinstance(scenarios, dict) or not scenarios:
        return _failure("At least one scenario is required.")

    prepared = []
    for name, raw in scenarios.items():
        prepared.append(_prepare_scenario(name, raw, using_placeholders))
    weight_problem = _weight_problem(weights, [item["name"] for item in prepared])

    if all(item["error"] for item in prepared):
        failure = _failure(_join_scenario_errors(prepared))
        failure["ticker"] = symbol
        failure["scenarios"] = {item["name"]: _unvalued(item) for item in prepared}
        if weight_problem:
            failure["error"] = _join_errors(failure["error"], weight_problem)
        return failure

    load_facts = fundamentals_fetcher or fetch_fundamentals
    load_price = price_fetcher or fetch_price
    fundamentals = load_facts(symbol)
    if not isinstance(fundamentals, dict):
        return _failure("Fundamentals did not come back as a result.", ticker=symbol)
    if not fundamentals.get("ok"):
        failure = _failure(
            fundamentals.get("error") or f"Fundamentals for {symbol} were incomplete.",
            ticker=symbol,
        )
        failure["company_name"] = fundamentals.get("company_name")
        failure["warnings"] = list(fundamentals.get("warnings") or [])
        failure["inputs"] = _inputs_from(fundamentals, None)
        return failure

    price = load_price(symbol)
    if not isinstance(price, dict):
        price = {"error": f"No market price was returned for {symbol}."}
    else:
        price = dict(price)

    valued = {}
    for item in prepared:
        valued[item["name"]] = _value_one(item, fundamentals, price)

    result = {
        "ticker": symbol,
        "company_name": fundamentals.get("company_name") or "",
        "cik": fundamentals.get("cik"),
        "ok": True,
        "error": None,
        "warnings": list(fundamentals.get("warnings") or []),
        "method": METHOD,
        "inputs": _inputs_from(fundamentals, price if "value" in price else None),
        "scenarios": valued,
        "weighted_value": None,
    }
    if using_placeholders:
        result["warnings"].insert(0, _placeholder_warning(scenarios))

    errors = [f"{name}: {case['error']}" for name, case in valued.items() if not case["ok"]]
    market_price = price.get("value")
    if price.get("error") or market_price is None:
        market_price = None
    weighted, weight_error = _weighted_value(weights, valued, market_price)
    if weight_problem:
        errors.append(weight_problem)
    elif weight_error:
        errors.append(weight_error)
    else:
        if weighted is not None:
            partial = weighted.pop("partial")
            if weighted["normalized"]:
                result["warnings"].append(
                    "The weights did not sum to 1, so they were scaled to 100% before blending."
                )
            if partial:
                missing = ", ".join(partial)
                result["warnings"].append(
                    f"No weight was given for {missing}, so those cases are left out of the weighted value."
                )
        result["weighted_value"] = weighted

    if price.get("error") or price.get("value") is None:
        errors.insert(0, price.get("error") or f"No market price was found for {symbol}.")
    if errors:
        result["ok"] = False
        result["error"] = " ".join(errors)
    return result


def format_scenarios(result: dict) -> str:
    """Plain-English summary of a scenario valuation."""
    symbol = result.get("ticker") or ""
    name = result.get("company_name") or symbol
    if not result.get("scenarios"):
        lines = [f"{name} ({symbol})".strip(), result.get("error") or "Valuation failed."]
        for warning in result.get("warnings") or []:
            lines.append(f"Note: {warning}")
        return "\n".join(lines)

    lines = [f"{name} ({symbol})".strip()]
    for case_name, case in result["scenarios"].items():
        if not case.get("ok"):
            lines.append(f"{case_name}: {case.get('error') or 'This case could not be valued.'}")
            continue
        numbers = case["result"]
        upside = numbers.get("upside_pct")
        upside_text = "upside n/a" if upside is None else f"upside {upside:+.1f}%"
        share = numbers.get("terminal_value_share_of_ev")
        share_text = "terminal value n/a" if share is None else f"terminal value {share * 100:.0f}% of enterprise value"
        label = case_name
        if case.get("placeholder"):
            label = f"{case_name} (placeholder)"
        lines.append(
            f"{label}: {_usd_share(numbers['intrinsic_value_per_share'])} per share, "
            f"{upside_text}, {share_text}."
        )
        lines.append(f"  {_driver_line(case)}")
        for warning in case.get("warnings") or []:
            lines.append(f"  Note: {warning}")

    weighted = result.get("weighted_value")
    if weighted:
        upside = weighted.get("upside_pct")
        upside_text = "upside n/a" if upside is None else f"upside {upside:+.1f}%"
        blend = ", ".join(
            f"{case_name} {weight * 100:.0f}%" for case_name, weight in weighted["weights"].items()
        )
        lines.append(
            f"Weighted value: {_usd_share(weighted['intrinsic_value_per_share'])} per share, "
            f"{upside_text}. Weights: {blend}."
        )
    if result.get("error"):
        lines.append(result["error"])
    for warning in result.get("warnings") or []:
        lines.append(f"Note: {warning}")
    return "\n".join(lines)


def load_scenario_file(path: str) -> dict:
    """Read a JSON or YAML file with `scenarios` and optional `weights`.

    Returns `{"scenarios": {...}, "weights": {...} or None}`. Raises ValueError
    with a plain-English sentence when the file cannot be used.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except FileNotFoundError:
        raise ValueError(f"No scenario file was found at {path}.") from None
    except OSError as exc:
        raise ValueError(f"The scenario file could not be read: {exc.strerror or exc}.") from None

    suffix = path.lower().rsplit(".", 1)[-1] if "." in path else ""
    if suffix in {"yaml", "yml"}:
        payload = _load_yaml(text, path)
    elif suffix == "json":
        payload = _load_json(text)
    else:
        try:
            payload = _load_json(text)
        except ValueError:
            payload = _load_yaml(text, path)

    if not isinstance(payload, dict):
        raise ValueError("The scenario file must be an object with a scenarios field.")
    extra = set(payload) - {"scenarios", "weights"}
    if extra:
        names = ", ".join(sorted(extra))
        raise ValueError(f"The scenario file has unexpected fields: {names}.")
    scenarios = payload.get("scenarios")
    if not isinstance(scenarios, dict) or not scenarios:
        raise ValueError("The scenario file needs a scenarios object with at least one case.")
    weights = payload.get("weights", None)
    if weights is not None and not isinstance(weights, dict):
        raise ValueError("Weights must be an object of scenario name to weight.")
    return {"scenarios": scenarios, "weights": weights}


def _load_json(text: str) -> dict:
    import json

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"The scenario file is not valid JSON ({exc.msg}).") from None


def _load_yaml(text: str, path: str):
    try:
        import yaml
    except ImportError:
        raise ValueError(
            "Reading a YAML scenario file needs PyYAML. "
            "Install valuation/requirements.txt, or pass a JSON file."
        ) from None
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError:
        raise ValueError(f"The scenario file is not valid YAML ({path}).") from None


def _prepare_scenario(name, raw, placeholder: bool) -> dict:
    label = name if isinstance(name, str) and name.strip() else ""
    if not label or label != name:
        return {
            "name": str(name),
            "error": "Each scenario name must be a non-empty string.",
            "assumptions": None,
            "placeholder": False,
            "driver": None,
        }
    if not isinstance(raw, dict):
        return {
            "name": label,
            "error": "A scenario must be an object of assumptions.",
            "assumptions": None,
            "placeholder": False,
            "driver": None,
        }
    unknown = sorted(set(raw) - set(_ALLOWED_KEYS))
    if unknown:
        return {
            "name": label,
            "error": f"Unknown assumption: {unknown[0]}.",
            "assumptions": None,
            "placeholder": False,
            "driver": None,
        }

    uses_margin = any(key in raw for key in _MARGIN_KEYS)
    uses_growth = any(key in raw for key in _GROWTH_KEYS)
    if uses_margin and uses_growth:
        return {
            "name": label,
            "error": "Use either free-cash-flow growth or a margin path, not both.",
            "assumptions": None,
            "placeholder": False,
            "driver": None,
        }

    if uses_margin:
        missing = [key for key in _MARGIN_KEYS if key not in raw]
        if missing:
            return {
                "name": label,
                "error": f"The margin path needs a {missing[0].replace('_', ' ')}.",
                "assumptions": None,
                "placeholder": False,
                "driver": None,
            }
        assumptions = {
            "driver": "margin_path",
            "revenue_growth": raw["revenue_growth"],
            "start_margin": raw["start_margin"],
            "end_margin": raw["end_margin"],
            "years": raw.get("years", DEFAULTS["years"]),
            "discount_rate": raw.get("discount_rate", DEFAULTS["discount_rate"]),
            "terminal_growth": raw.get("terminal_growth", DEFAULTS["terminal_growth"]),
        }
    else:
        assumptions = {
            "driver": "fcf_fade" if "fade_growth" in raw else "fcf_growth",
            "growth_rate": raw.get("growth_rate", DEFAULTS["growth_rate"]),
            "years": raw.get("years", DEFAULTS["years"]),
            "discount_rate": raw.get("discount_rate", DEFAULTS["discount_rate"]),
            "terminal_growth": raw.get("terminal_growth", DEFAULTS["terminal_growth"]),
        }
        if "fade_growth" in raw:
            assumptions["fade_growth"] = raw["fade_growth"]

    problem = _assumption_problem(assumptions)
    if problem:
        return {
            "name": label,
            "error": problem,
            "assumptions": assumptions,
            "placeholder": False,
            "driver": assumptions["driver"],
        }
    return {
        "name": label,
        "error": None,
        "assumptions": assumptions,
        "placeholder": placeholder,
        "driver": assumptions["driver"],
    }


def _assumption_problem(assumptions: dict) -> str | None:
    years = assumptions["years"]
    discount = assumptions["discount_rate"]
    terminal = assumptions["terminal_growth"]
    if isinstance(years, bool) or not isinstance(years, int) or not 1 <= years <= 100:
        return "Years must be a whole number from 1 to 100."
    labeled = [
        ("discount rate", discount),
        ("terminal growth", terminal),
    ]
    if assumptions["driver"] == "margin_path":
        labeled.extend(
            [
                ("revenue growth", assumptions["revenue_growth"]),
                ("start margin", assumptions["start_margin"]),
                ("end margin", assumptions["end_margin"]),
            ]
        )
    else:
        labeled.append(("growth rate", assumptions["growth_rate"]))
        if assumptions["driver"] == "fcf_fade":
            labeled.append(("fade growth", assumptions["fade_growth"]))
    for label, value in labeled:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return f"The {label} must be a finite number."
    if assumptions["driver"] == "fcf_fade" and years < 2:
        return "A two-stage fade needs at least 2 years."
    if assumptions["driver"] == "margin_path" and assumptions["revenue_growth"] <= -1:
        return "Revenue growth must be greater than -100%."
    if discount <= terminal:
        return "The discount rate must be greater than the terminal growth rate."
    if discount <= -1:
        return "The discount rate must be greater than -100%."
    return None


def _value_one(item: dict, fundamentals: dict, price: dict) -> dict:
    assumptions = item["assumptions"]
    if item["error"]:
        return _unvalued(item)
    try:
        cash_flows, details = _cash_flows(item, fundamentals)
        valued = discount_cash_flows(
            cash_flows,
            discount_rate=assumptions["discount_rate"],
            terminal_growth=assumptions["terminal_growth"],
            net_debt=fundamentals["net_debt"]["value"],
            shares=fundamentals["shares_outstanding"]["value"],
            details=details,
        )
    except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
        failed = dict(item)
        failed["error"] = str(exc) or "The valuation inputs could not be used."
        return _unvalued(failed)

    warnings = []
    share = valued["terminal_value_share_of_ev"]
    if share is not None and share > TERMINAL_SHARE_LIMIT:
        warnings.append(
            "The terminal value is "
            f"{share * 100:.0f}% of enterprise value. Above 60%, most of the value "
            "is in the perpetuity, so the result is sensitive to the terminal growth rate "
            "and the discount rate."
        )
    upside = None
    if price.get("value") is not None and not price.get("error"):
        try:
            upside = upside_pct(valued["intrinsic_value_per_share"], price["value"])
        except ValueError as exc:
            upside = None
            price["error"] = str(exc)
    return {
        "ok": True,
        "error": None,
        "warnings": warnings,
        "placeholder": item["placeholder"],
        "driver": item["driver"],
        "assumptions": assumptions,
        "projection": valued["projection"],
        "terminal_value": valued["terminal_value"],
        "terminal_value_present_value": valued["terminal_value_present_value"],
        "enterprise_value": valued["enterprise_value"],
        "equity_value": valued["equity_value"],
        "result": {
            "intrinsic_value_per_share": valued["intrinsic_value_per_share"],
            "upside_pct": upside,
            "terminal_value_share_of_ev": share,
        },
    }


def _cash_flows(item: dict, fundamentals: dict) -> tuple[list[float], list[dict] | None]:
    assumptions = item["assumptions"]
    if assumptions["driver"] == "margin_path":
        revenue = (fundamentals.get("revenue") or {}).get("value")
        if revenue is None:
            raise ValueError("This case needs annual revenue, and the filing did not report it.")
        return project_margin_fcf(
            revenue,
            assumptions["revenue_growth"],
            assumptions["start_margin"],
            assumptions["end_margin"],
            assumptions["years"],
        )
    fcf0 = fundamentals["free_cash_flow"]["value"]
    if assumptions["driver"] == "fcf_fade":
        return project_fading_fcf(
            fcf0,
            assumptions["growth_rate"],
            assumptions["fade_growth"],
            assumptions["years"],
        )
    return project_fcf(fcf0, assumptions["growth_rate"], assumptions["years"]), None


def _weighted_value(weights, scenarios: dict, market_price):
    if weights is None:
        return None, None
    if not isinstance(weights, dict) or not weights:
        return None, "Weights must name at least one scenario."
    problem = _weight_problem(weights, list(scenarios))
    if problem:
        return None, problem
    usable = {}
    for name, weight in weights.items():
        case = scenarios[name]
        if not case.get("ok"):
            return None, f"No weighted value, because {name} could not be valued."
        usable[name] = (float(weight), case["result"]["intrinsic_value_per_share"])
    total = sum(weight for weight, _value in usable.values())
    normalized = {name: weight / total for name, (weight, _value) in usable.items()}
    blended = sum(normalized[name] * value for name, (_weight, value) in usable.items())
    upside = None
    if market_price is not None and market_price > 0:
        upside = upside_pct(blended, market_price)
    omitted = [name for name in scenarios if name not in weights]
    return {
        "intrinsic_value_per_share": blended,
        "upside_pct": upside,
        "weights": normalized,
        "normalized": abs(total - 1) > 1e-9,
        "partial": omitted,
    }, None


def _weight_problem(weights, names: list[str]) -> str | None:
    if weights is None:
        return None
    if not isinstance(weights, dict):
        return "Weights must be an object of scenario name to weight."
    if not weights:
        return "Weights must name at least one scenario."
    unknown = [name for name in weights if name not in names]
    if unknown:
        return f"Unknown scenario in weights: {unknown[0]}."
    for name, weight in weights.items():
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(weight):
            return f"The weight for {name} must be a finite number."
        if weight < 0:
            return f"The weight for {name} must be zero or positive."
    if sum(float(weight) for weight in weights.values()) == 0:
        return "The weights must sum to more than zero."
    return None


def _unvalued(item: dict) -> dict:
    return {
        "ok": False,
        "error": item.get("error") or "This case could not be valued.",
        "warnings": [],
        "placeholder": bool(item.get("placeholder")),
        "driver": item.get("driver"),
        "assumptions": item.get("assumptions"),
        "projection": None,
        "terminal_value": None,
        "terminal_value_present_value": None,
        "enterprise_value": None,
        "equity_value": None,
        "result": None,
    }


def _placeholder_warning(scenarios: dict) -> str:
    base = scenarios.get("base") if isinstance(scenarios.get("base"), dict) else None
    if base and "growth_rate" in base and "discount_rate" in base:
        growth = base["growth_rate"]
        discount = base["discount_rate"]
        base_text = (
            f"Base growth is {growth * 100:.1f}% and the base discount rate is {discount * 100:.1f}%. "
        )
    else:
        base_text = ""
    return (
        "Bear, base, and bull are placeholders, not a forecast. "
        + base_text
        + "Bear is 5 percentage points less growth and 2 percentage points more discount. "
        "Bull is 5 percentage points more growth and 2 percentage points less discount."
    )


def _driver_line(case: dict) -> str:
    assumptions = case["assumptions"]
    years = assumptions["years"]
    discount = assumptions["discount_rate"] * 100
    terminal = assumptions["terminal_growth"] * 100
    tail = f"for {years} years, discount {discount:.1f}%, terminal growth {terminal:.1f}%."
    if case["driver"] == "margin_path":
        return (
            "Margin path: revenue growth "
            f"{assumptions['revenue_growth'] * 100:.1f}%, "
            f"free-cash-flow margin {assumptions['start_margin'] * 100:.1f}% to "
            f"{assumptions['end_margin'] * 100:.1f}%, "
            + tail
        )
    if case["driver"] == "fcf_fade":
        return (
            "Free-cash-flow growth fading from "
            f"{assumptions['growth_rate'] * 100:.1f}% to {assumptions['fade_growth'] * 100:.1f}% "
            + tail
        )
    return f"Free-cash-flow growth {assumptions['growth_rate'] * 100:.1f}% " + tail


def _inputs_from(fundamentals: dict, price: dict | None) -> dict:
    return {
        "revenue": fundamentals.get("revenue"),
        "margin": fundamentals.get("margin"),
        "free_cash_flow": fundamentals.get("free_cash_flow"),
        "shares_outstanding": fundamentals.get("shares_outstanding"),
        "net_debt": fundamentals.get("net_debt"),
        "market_price": price,
    }


def _failure(error: str, ticker: str = "") -> dict:
    return {
        "ticker": ticker,
        "company_name": None,
        "cik": None,
        "ok": False,
        "error": error,
        "warnings": [],
        "method": METHOD,
        "inputs": None,
        "scenarios": None,
        "weighted_value": None,
    }


def _join_scenario_errors(prepared: list[dict]) -> str:
    return " ".join(f"{item['name']}: {item['error']}" for item in prepared if item["error"])


def _join_errors(first: str | None, second: str) -> str:
    if first:
        return f"{first} {second}"
    return second


def _usd_share(value: float) -> str:
    return f"${value:,.2f}"
