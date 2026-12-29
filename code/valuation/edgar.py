"""Pull fundamentals from SEC EDGAR companyfacts.

Free cash flow is trailing-twelve-month cash from operations minus capital
spending when the 10-K and 10-Qs can be bridged, and the last fiscal year
otherwise. Net debt is interest-bearing debt plus reported lease liabilities,
minus cash.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import date

from .flows import collect_flows, diluted_average, latest_diluted, trailing_total

USER_AGENT = os.environ.get(
    "EDGAR_USER_AGENT",
    "EquityResearchDCF/1.2 (set-EDGAR_USER_AGENT-env-var)",
)
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"

ANNUAL_FORMS = {"10-K", "10-K/A", "20-F", "20-F/A", "40-F", "40-F/A"}
INSTANT_FORMS = ANNUAL_FORMS | {"10-Q", "10-Q/A"}

REVENUE_CONCEPTS = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "SalesRevenueServicesNet",
)
CAPEX_CONCEPTS = (
    "PaymentsToAcquirePropertyPlantAndEquipment",
    "PaymentsToAcquireProductiveAssets",
)
CFO_CONCEPT = "NetCashProvidedByUsedInOperatingActivities"
CASH_CONCEPTS = (
    "CashAndCashEquivalentsAtCarryingValue",
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
)
DEBT_CONCEPTS = (
    "LongTermDebt",
    "LongTermDebtNoncurrent",
    "LongTermDebtCurrent",
    "DebtCurrent",
    "ShortTermBorrowings",
    "CommercialPaper",
)
MARGIN_CONCEPTS = (
    ("operating_margin", "OperatingIncomeLoss"),
    ("gross_margin", "GrossProfit"),
    ("net_margin", "NetIncomeLoss"),
)
SHARE_CONCEPTS = (
    ("dei", "EntityCommonStockSharesOutstanding"),
    ("us-gaap", "CommonStockSharesOutstanding"),
)
DILUTED_SHARES = "WeightedAverageNumberOfDilutedSharesOutstanding"
LEASE_GROUPS = (
    (
        "OperatingLeaseLiability",
        ("OperatingLeaseLiabilityCurrent", "OperatingLeaseLiabilityNoncurrent"),
    ),
    (
        "FinanceLeaseLiability",
        ("FinanceLeaseLiabilityCurrent", "FinanceLeaseLiabilityNoncurrent"),
    ),
)

_TICKER_CACHE: dict[str, dict] | None = None


class EdgarError(Exception):
    """SEC data could not be read. The message is safe to show to a person."""


def pad_cik(cik: int | str) -> str:
    return str(int(cik)).zfill(10)


def fetch_fundamentals(ticker: str) -> dict:
    """Download companyfacts for `ticker` and parse the valuation inputs."""
    symbol = ticker.strip().upper()
    try:
        identity = _lookup_ticker(symbol)
        payload = _get_json(COMPANYFACTS_URL.format(cik=identity["cik"]))
    except EdgarError as exc:
        return {"ok": False, "error": str(exc), "ticker": symbol, "warnings": []}
    parsed = parse_companyfacts(payload, symbol)
    parsed["cik"] = identity["cik"]
    if not parsed.get("company_name"):
        parsed["company_name"] = identity["name"]
    return parsed


def parse_companyfacts(payload: dict, ticker: str) -> dict:
    """Parse one companyfacts document. Does not use the network."""
    symbol = ticker.strip().upper()
    warnings: list[str] = []
    facts = payload.get("facts") or {}
    company_name = payload.get("entityName") or ""
    base = {
        "ok": False,
        "error": None,
        "ticker": symbol,
        "company_name": company_name,
        "cik": pad_cik(payload["cik"]) if payload.get("cik") is not None else None,
        "warnings": warnings,
        "revenue": None,
        "margin": None,
        "free_cash_flow": None,
        "shares_outstanding": None,
        "net_debt": None,
    }

    cash_flow = _free_cash_flow(facts, warnings)
    window = None if cash_flow is None else cash_flow.pop("_window")
    if cash_flow is None:
        cfo_annual = _latest_annual(facts, "us-gaap", CFO_CONCEPT)
        if cfo_annual is None:
            base["error"] = (
                f"No annual cash from operations was found in SEC companyfacts for {symbol}."
            )
        else:
            base["error"] = (
                f"No annual capital spending was found for the {cfo_annual['end']} cash-flow year of {symbol}."
            )
        return base
    base["free_cash_flow"] = cash_flow

    revenue_concept, revenue, shifted = _revenue_for_period(facts, cash_flow["anchor_fiscal_year_end"])
    if revenue is None:
        warnings.append("No annual revenue tag was found in SEC companyfacts.")
    else:
        if shifted:
            warnings.append(
                f"Revenue is as of {revenue['end']}, which is not the {cash_flow['anchor_fiscal_year_end']} fiscal year."
            )
        base["revenue"] = _fact(revenue_concept, revenue, "USD")
        margin = _margin_for_period(facts, revenue)
        if margin is None:
            warnings.append("No operating, gross, or net income was found for the revenue year.")
        else:
            base["margin"] = margin

    shares = _shares_for_window(facts, window, warnings)
    if shares is None:
        base["error"] = f"No share count was found in SEC companyfacts for {symbol}."
        return base
    base["shares_outstanding"] = shares

    net_debt = _net_debt(facts, warnings)
    if net_debt is None:
        base["error"] = (
            f"Net debt could not be assembled from SEC companyfacts for {symbol}. "
            "The long-term debt tags do not show whether current maturities are already included."
        )
        return base
    base["net_debt"] = net_debt
    base["ok"] = True
    return base


def _free_cash_flow(facts: dict, warnings: list[str]) -> dict | None:
    cfo_series = collect_flows(facts, CFO_CONCEPT)
    annuals = [item for item in cfo_series if item["span"] == 4]
    if not annuals:
        return None
    annuals.sort(key=lambda item: item["end"])
    annual_end = annuals[-1]["end"]
    capex_concept, capex_series = _capex_series(facts, annual_end)
    if capex_series is None:
        return None
    capex_annual = [
        item for item in capex_series if item["span"] == 4 and abs(_day_gap(item["end"], annual_end)) <= 5
    ]
    capex_annual.sort(key=lambda item: (item["end"], item["filed"]))
    if capex_annual[-1]["val"] < 0:
        warnings.append(
            "Capital spending was reported as a negative number and was treated as an outflow."
        )
        capex_series = [{**item, "val": -item["val"]} for item in capex_series]
        capex_annual = [
            item for item in capex_series if item["span"] == 4 and abs(_day_gap(item["end"], annual_end)) <= 5
        ]
        capex_annual.sort(key=lambda item: (item["end"], item["filed"]))

    cfo = trailing_total(cfo_series)
    capex = trailing_total(capex_series)
    if cfo is None or capex is None:
        return None
    if (
        cfo["basis"] == "trailing_twelve_months"
        and capex["basis"] == "trailing_twelve_months"
        and abs(_day_gap(cfo["as_of"], capex["as_of"])) <= 5
    ):
        window = cfo
        basis = "trailing_twelve_months"
        as_of = cfo["as_of"]
        period_start = cfo["period_start"]
        form = cfo["form"]
        filed = cfo["filed"]
        quarters = _zip_quarters(cfo.get("quarters"), capex.get("quarters"))
        if quarters is not None:
            bridged = sum(quarter["free_cash_flow"] for quarter in quarters)
            if abs(bridged - (cfo["value"] - capex["value"])) > 1:
                quarters = None
        source = (
            "SEC EDGAR companyfacts trailing twelve months: "
            f"us-gaap:{CFO_CONCEPT} minus us-gaap:{capex_concept}. "
            "Quarterly figures are year-to-date in the filing, so each quarter is the "
            "year-to-date total minus the prior year-to-date total."
        )
    else:
        if any(item["end"] > annual_end and item["span"] in {1, 2, 3} for item in cfo_series):
            reason = cfo.get("fallback_reason") or capex.get("fallback_reason") or "the quarterly bridge was incomplete"
            warnings.append(
                "Trailing-twelve-month free cash flow could not be built from the 10-K and 10-Qs "
                f"({reason}), so the last fiscal year was used."
            )
        cfo_annual = [item for item in cfo_series if item["span"] == 4 and item["end"] == annual_end][-1]
        capex_year = capex_annual[-1]
        cfo = {
            "value": cfo_annual["val"],
            "as_of": cfo_annual["end"],
            "period_start": cfo_annual["start"],
            "form": cfo_annual["form"],
            "filed": cfo_annual["filed"],
            "anchor": cfo_annual,
            "basis": "fiscal_year",
            "current": None,
            "prior": None,
        }
        capex = {"value": capex_year["val"], "as_of": capex_year["end"]}
        window = cfo
        basis = "fiscal_year"
        as_of = cfo_annual["end"]
        period_start = cfo_annual["start"]
        form = cfo_annual["form"]
        filed = cfo_annual["filed"]
        quarters = None
        source = (
            "SEC EDGAR companyfacts fiscal year: "
            f"us-gaap:{CFO_CONCEPT} minus us-gaap:{capex_concept}"
        )

    return {
        "value": cfo["value"] - capex["value"],
        "unit": "USD",
        "basis": basis,
        "source": source,
        "as_of": as_of,
        "period_start": period_start,
        "form": form,
        "filed": filed,
        "anchor_fiscal_year_end": annual_end,
        "operating_cash_flow": {
            "value": cfo["value"],
            "unit": "USD",
            "concept": CFO_CONCEPT,
            "source": f"SEC EDGAR companyfacts {CFO_CONCEPT}",
            "as_of": as_of,
            "period_start": period_start,
            "basis": basis,
        },
        "capex": {
            "value": capex["value"],
            "unit": "USD",
            "concept": capex_concept,
            "source": f"SEC EDGAR companyfacts {capex_concept}",
            "as_of": capex["as_of"],
            "basis": basis,
        },
        "quarters": quarters,
        "_window": window,
    }


def _capex_series(facts: dict, annual_end: str) -> tuple[str | None, list[dict] | None]:
    best = None
    for index, concept in enumerate(CAPEX_CONCEPTS):
        series = collect_flows(facts, concept)
        matching = [item for item in series if item["span"] == 4 and abs(_day_gap(item["end"], annual_end)) <= 5]
        if not matching:
            continue
        latest_end = max(item["end"] for item in series)
        rank = (latest_end, -index)
        if best is None or rank > best[0]:
            best = (rank, concept, series)
    if best is None:
        return None, None
    return best[1], best[2]


def _zip_quarters(cfo_quarters: list[dict] | None, capex_quarters: list[dict] | None) -> list[dict] | None:
    if not cfo_quarters or not capex_quarters or len(cfo_quarters) != len(capex_quarters):
        return None
    combined = []
    for cfo_quarter, capex_quarter in zip(cfo_quarters, capex_quarters):
        if cfo_quarter["end"] != capex_quarter["end"]:
            return None
        combined.append(
            {
                "start": cfo_quarter["start"],
                "end": cfo_quarter["end"],
                "operating_cash_flow": cfo_quarter["value"],
                "capex": capex_quarter["value"],
                "free_cash_flow": cfo_quarter["value"] - capex_quarter["value"],
            }
        )
    return combined


def _shares_for_window(facts: dict, window: dict, warnings: list[str]) -> dict | None:
    series = collect_flows(facts, DILUTED_SHARES, unit="shares")
    matched = diluted_average(series, window) if window else None
    if matched is None:
        matched = latest_diluted(series)
    if matched is not None:
        used = _share_used(matched)
        return {
            "value": matched["value"],
            "unit": "shares",
            "concept": f"us-gaap:{matched['concept']}",
            "basis": matched["basis"],
            "source": f"SEC EDGAR companyfacts us-gaap:{matched['concept']}",
            "as_of": matched["as_of"],
            "period_start": matched["period_start"],
            "form": matched["form"],
            "filed": matched["filed"],
            "used": used,
        }
    outstanding = _latest_shares(facts)
    if outstanding is None:
        return None
    warnings.append(
        "Diluted weighted-average shares were not found, so the latest reported shares outstanding were used."
    )
    outstanding["basis"] = "reported_shares_outstanding"
    outstanding["used"] = (
        "Latest reported shares outstanding. Diluted weighted-average shares were not in the filing."
    )
    return outstanding


def _share_used(matched: dict) -> str:
    if matched["basis"] == "ttm_diluted_weighted_average":
        return (
            "Diluted weighted-average shares for the same trailing twelve months as free cash flow "
            f"(ended {matched['as_of']})."
        )
    if matched["basis"] == "fiscal_year_diluted_weighted_average":
        return (
            "Diluted weighted-average shares for the same fiscal year as free cash flow "
            f"(ended {matched['as_of']})."
        )
    return (
        "Latest diluted weighted-average share count, for "
        f"{matched['period_start']} to {matched['as_of']}. "
        "It does not cover the full free-cash-flow period."
    )


def _day_gap(left: str, right: str) -> int:
    return (date.fromisoformat(left) - date.fromisoformat(right)).days


def _lookup_ticker(symbol: str) -> dict:
    global _TICKER_CACHE
    if _TICKER_CACHE is None:
        payload = _get_json(TICKERS_URL)
        cache: dict[str, dict] = {}
        for row in payload.values():
            ticker = str(row.get("ticker", "")).upper()
            if not ticker or ticker in cache:
                continue
            cache[ticker] = {
                "cik": pad_cik(row["cik_str"]),
                "name": row.get("title") or "",
            }
        _TICKER_CACHE = cache
    identity = _TICKER_CACHE.get(symbol)
    if identity is None:
        raise EdgarError(f"No SEC company matches the ticker {symbol}.")
    return identity


def _get_json(url: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 403:
            raise EdgarError(
                "SEC EDGAR refused the request. Set EDGAR_USER_AGENT to a name and "
                "contact email, which is what SEC asks automated readers to send."
            ) from exc
        raise EdgarError(f"SEC EDGAR returned HTTP {exc.code} for {url}.") from exc
    except urllib.error.URLError as exc:
        raise EdgarError(f"Could not reach SEC EDGAR: {exc.reason}.") from exc
    except TimeoutError as exc:
        raise EdgarError("SEC EDGAR did not answer in time.") from exc
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise EdgarError("SEC EDGAR returned a response that was not JSON.") from exc


def _units(facts: dict, namespace: str, concept: str) -> list[dict]:
    node = (facts.get(namespace) or {}).get(concept) or {}
    units = node.get("units") or {}
    if namespace == "dei" or concept.endswith("SharesOutstanding"):
        return list(units.get("shares") or units.get("pure") or [])
    return list(units.get("USD") or [])


def _is_annual(item: dict) -> bool:
    if item.get("form") not in ANNUAL_FORMS:
        return False
    if item.get("fp") in {"Q1", "Q2", "Q3", "Q4"}:
        return False
    start, end, value = item.get("start"), item.get("end"), item.get("val")
    if not start or not end or value is None:
        return False
    length = (date.fromisoformat(end) - date.fromisoformat(start)).days
    return 300 <= length <= 380


def _latest_annual(facts: dict, namespace: str, concept: str) -> dict | None:
    rows = [item for item in _units(facts, namespace, concept) if _is_annual(item)]
    if not rows:
        return None
    rows.sort(key=lambda item: (item["end"], item.get("fp") == "FY", item.get("filed") or "", item["val"]))
    return rows[-1]


def _annual_on_end(facts: dict, concept: str, end: str) -> dict | None:
    rows = [
        item
        for item in _units(facts, "us-gaap", concept)
        if _is_annual(item) and item["end"] == end
    ]
    if not rows:
        return None
    rows.sort(key=lambda item: (item.get("fp") == "FY", item.get("filed") or "", item["val"]))
    return rows[-1]


def _capex_matching(facts: dict, end: str) -> tuple[str | None, dict | None]:
    for concept in CAPEX_CONCEPTS:
        fact = _annual_on_end(facts, concept, end)
        if fact is not None:
            return concept, fact
    return None, None


def _revenue_for_period(facts: dict, end: str) -> tuple[str | None, dict | None, bool]:
    for concept in REVENUE_CONCEPTS:
        fact = _annual_on_end(facts, concept, end)
        if fact is not None:
            return concept, fact, False
    best_concept = None
    best = None
    for concept in REVENUE_CONCEPTS:
        fact = _latest_annual(facts, "us-gaap", concept)
        if fact is not None and (best is None or fact["end"] > best["end"]):
            best = fact
            best_concept = concept
    return best_concept, best, best is not None


def _margin_for_period(facts: dict, revenue: dict) -> dict | None:
    if not revenue["val"]:
        return None
    for kind, concept in MARGIN_CONCEPTS:
        fact = _annual_on_end(facts, concept, revenue["end"])
        if fact is None:
            continue
        return {
            "value": fact["val"] / revenue["val"],
            "unit": "ratio",
            "kind": kind,
            "source": f"SEC EDGAR companyfacts us-gaap:{concept} divided by annual revenue",
            "as_of": revenue["end"],
            "form": fact.get("form"),
            "filed": fact.get("filed"),
            "numerator": _fact(concept, fact, "USD"),
        }
    return None


def _latest_instant(facts: dict, namespace: str, concept: str) -> dict | None:
    rows = []
    for item in _units(facts, namespace, concept):
        if item.get("start") or item.get("val") is None or not item.get("end"):
            continue
        if item.get("form") not in INSTANT_FORMS:
            continue
        rows.append(item)
    if not rows:
        return None
    rows.sort(key=lambda item: (item["end"], item.get("filed") or ""))
    return rows[-1]


def _latest_shares(facts: dict) -> dict | None:
    best = None
    best_concept = None
    best_namespace = None
    for namespace, concept in SHARE_CONCEPTS:
        fact = _latest_instant(facts, namespace, concept)
        if fact is None:
            continue
        if best is None or (fact["end"], fact.get("filed") or "") > (best["end"], best.get("filed") or ""):
            best = fact
            best_concept = concept
            best_namespace = namespace
    if best is None:
        return None
    reported = _fact(f"{best_namespace}:{best_concept}", best, "shares")
    reported["source"] = f"SEC EDGAR companyfacts {best_namespace}:{best_concept}"
    return reported


def _instant_map(facts: dict, concept: str) -> dict[str, dict]:
    chosen: dict[str, dict] = {}
    for item in _units(facts, "us-gaap", concept):
        if item.get("start") or item.get("val") is None or not item.get("end"):
            continue
        if item.get("form") not in INSTANT_FORMS:
            continue
        current = chosen.get(item["end"])
        if current is None or (item.get("filed") or "") >= (current.get("filed") or ""):
            chosen[item["end"]] = item
    return chosen


def _classify_debt(long_term: float, noncurrent: float, current_portion: float | None) -> str | None:
    """Tell whether the long-term-debt tag already includes current maturities.

    When the current portion is about zero, both readings fit, so the caller
    keeps looking at an earlier period.
    """
    current = 0.0 if current_portion is None else current_portion
    includes = abs(long_term - (noncurrent + current)) <= 1
    excludes = abs(long_term - noncurrent) <= 1
    if includes and not excludes:
        return "includes_current"
    if excludes and not includes:
        return "excludes_current"
    return None


def _short_term_extra(values: dict[str, float | None]) -> float:
    """Short-term debt that is not already the current portion of long-term debt."""
    debt_current = values.get("DebtCurrent")
    current_portion = values.get("LongTermDebtCurrent") or 0.0
    if debt_current is not None:
        return max(debt_current - current_portion, 0.0)
    return (values.get("CommercialPaper") or 0.0) + (values.get("ShortTermBorrowings") or 0.0)


def _debt_convention(maps: dict[str, dict[str, dict]]) -> str | None:
    ends = set(maps["LongTermDebt"]) & set(maps["LongTermDebtNoncurrent"])
    for end in sorted(ends, reverse=True):
        current = maps["LongTermDebtCurrent"].get(end)
        kind = _classify_debt(
            maps["LongTermDebt"][end]["val"],
            maps["LongTermDebtNoncurrent"][end]["val"],
            None if current is None else current["val"],
        )
        if kind is not None:
            return kind
    return None


def _values_on(maps: dict[str, dict[str, dict]], end: str) -> dict[str, float | None]:
    values: dict[str, float | None] = {}
    for concept, series in maps.items():
        fact = series.get(end)
        values[concept] = None if fact is None else fact["val"]
    return values


def _assemble_debt(
    values: dict[str, float | None], convention: str | None
) -> tuple[float, str, list[str]] | None:
    """Return total debt, a plain-English method, and the tags that explain it.

    Tag values are the reported figures. They add up to the total when current
    maturities are not already inside the long-term debt tag. When they are,
    the total is the long-term debt tag plus only the short-term amount above
    that current portion.
    """
    long_term = values.get("LongTermDebt")
    noncurrent = values.get("LongTermDebtNoncurrent")
    current_portion = values.get("LongTermDebtCurrent")
    debt_current = values.get("DebtCurrent")
    commercial_paper = values.get("CommercialPaper") or 0.0
    short_term = values.get("ShortTermBorrowings") or 0.0

    if noncurrent is not None and long_term is not None:
        kind = _classify_debt(long_term, noncurrent, current_portion) or convention
        if kind == "includes_current":
            return _with_extra(long_term, values, "LongTermDebt")
        if kind == "excludes_current":
            if debt_current is not None:
                return noncurrent + debt_current, "LongTermDebtNoncurrent plus DebtCurrent", [
                    "LongTermDebtNoncurrent",
                    "DebtCurrent",
                ]
            return _named_sum(
                [
                    ("LongTermDebtNoncurrent", noncurrent),
                    ("LongTermDebtCurrent", current_portion),
                    ("CommercialPaper", values.get("CommercialPaper")),
                    ("ShortTermBorrowings", values.get("ShortTermBorrowings")),
                ],
                "LongTermDebtNoncurrent plus current borrowings",
            )
    if noncurrent is not None:
        if debt_current is not None:
            return noncurrent + debt_current, "LongTermDebtNoncurrent plus DebtCurrent", [
                "LongTermDebtNoncurrent",
                "DebtCurrent",
            ]
        return _named_sum(
            [
                ("LongTermDebtNoncurrent", noncurrent),
                ("LongTermDebtCurrent", current_portion),
                ("CommercialPaper", values.get("CommercialPaper")),
                ("ShortTermBorrowings", values.get("ShortTermBorrowings")),
            ],
            "LongTermDebtNoncurrent plus current borrowings",
        )
    if long_term is None:
        return None
    if convention == "includes_current":
        return _with_extra(long_term, values, "LongTermDebt")
    if convention == "excludes_current":
        if debt_current is not None:
            return long_term + debt_current, "LongTermDebt plus DebtCurrent", [
                "LongTermDebt",
                "DebtCurrent",
            ]
        return _named_sum(
            [
                ("LongTermDebt", long_term),
                ("LongTermDebtCurrent", current_portion),
                ("CommercialPaper", values.get("CommercialPaper")),
                ("ShortTermBorrowings", values.get("ShortTermBorrowings")),
            ],
            "LongTermDebt plus current borrowings",
        )
    if debt_current is None and current_portion is None and commercial_paper == 0 and short_term == 0:
        return long_term, "LongTermDebt", ["LongTermDebt"]
    return None


def _with_extra(long_term: float, values: dict[str, float | None], long_name: str) -> tuple[float, str, list[str]]:
    extra = _short_term_extra(values)
    names = [long_name]
    if not extra:
        return long_term, f"{long_name}, which already includes current maturities", names
    if values.get("DebtCurrent") is not None:
        names.append("DebtCurrent")
    else:
        if values.get("CommercialPaper"):
            names.append("CommercialPaper")
        if values.get("ShortTermBorrowings"):
            names.append("ShortTermBorrowings")
    return long_term + extra, f"{long_name} plus other short-term debt", names


def _named_sum(parts: list[tuple[str, float | None]], method: str) -> tuple[float, str, list[str]]:
    total = 0.0
    names = []
    for name, value in parts:
        if value:
            total += value
            names.append(name)
    return total, method, names


def _net_debt(facts: dict, warnings: list[str]) -> dict | None:
    cash_maps = {concept: _instant_map(facts, concept) for concept in CASH_CONCEPTS}
    debt_maps = {concept: _instant_map(facts, concept) for concept in DEBT_CONCEPTS}
    any_debt = any(debt_maps.values())

    cash_concept = next((concept for concept in CASH_CONCEPTS if cash_maps[concept]), None)
    if cash_concept is None:
        return None
    if cash_concept != CASH_CONCEPTS[0]:
        warnings.append("Cash and equivalents were unavailable, so the cash figure includes restricted cash.")

    cash_dates = set(cash_maps[cash_concept])
    debt_dates: set[str] = set()
    for series in debt_maps.values():
        debt_dates.update(series)
    shared = sorted(cash_dates & debt_dates)
    if not any_debt:
        end = max(cash_dates)
        debt_value = 0.0
        method = "no debt tags found; debt treated as zero"
        used: list[tuple[str, dict]] = []
        warnings.append(
            "No standard debt tags were found in companyfacts. Debt is treated as zero, so net debt equals cash as a negative number."
        )
    else:
        if not shared:
            return None
        convention = _debt_convention(debt_maps)
        assembled = None
        end = shared[-1]
        for candidate in reversed(shared):
            values = _values_on(debt_maps, candidate)
            assembled = _assemble_debt(values, convention)
            if assembled is not None:
                end = candidate
                break
        if assembled is None:
            return None
        debt_value, method, names = assembled
        used = [(concept, debt_maps[concept][end]) for concept in names if end in debt_maps[concept]]
        latest_cash = max(cash_dates)
        if end != latest_cash:
            warnings.append(
                f"Debt could not be read on the {latest_cash} cash date, so net debt uses {end}."
            )

    cash_fact = cash_maps[cash_concept][end]
    components = [_fact(concept, fact, "USD") for concept, fact in used]
    leases = _leases(facts, end, warnings)
    lease_value = 0.0 if leases is None else leases["value"]
    source = f"SEC EDGAR companyfacts: {method}"
    if lease_value:
        source += f", plus {leases['method']}"
    source += f", minus {cash_concept}"
    return {
        "value": debt_value + lease_value - cash_fact["val"],
        "unit": "USD",
        "source": source,
        "as_of": end,
        "form": cash_fact.get("form"),
        "filed": cash_fact.get("filed"),
        "debt": {
            "value": debt_value,
            "unit": "USD",
            "method": method,
            "as_of": end,
            "components": components,
        },
        "leases": leases,
        "cash": _fact(cash_concept, cash_fact, "USD"),
    }


# A lease date this far from the debt date is a stale tag, not the current balance sheet.
_LEASE_WINDOW_DAYS = 400


def _leases(facts: dict, debt_end: str, warnings: list[str]) -> dict | None:
    """Operating and finance lease liabilities from the latest filing that has them.

    Current and noncurrent are added together. The single total tag is used only
    when that date does not report the two parts. The latest of those dates is
    used, which matches the debt date when the same filing reports both. The
    combined long-term-debt-and-capital-lease tag is not used, because that
    would count the debt a second time.
    """
    pieces = []
    for total_concept, part_concepts in LEASE_GROUPS:
        chosen = _lease_piece(facts, debt_end, total_concept, part_concepts)
        if chosen is None:
            continue
        pieces.append(chosen)
    if not pieces:
        return None
    as_of_dates = sorted({piece["as_of"] for piece in pieces})
    if as_of_dates != [debt_end]:
        shown = as_of_dates[0] if len(as_of_dates) == 1 else " and ".join(as_of_dates)
        warnings.append(
            f"Lease liabilities are as of {shown}, while debt and cash are as of {debt_end}."
        )
    components = []
    for piece in pieces:
        components.extend(piece["components"])
    return {
        "value": sum(piece["value"] for piece in pieces),
        "unit": "USD",
        "method": " plus ".join(piece["method"] for piece in pieces),
        "as_of": max(as_of_dates),
        "components": components,
    }


def _lease_piece(facts: dict, debt_end: str, total_concept: str, part_concepts: tuple[str, ...]) -> dict | None:
    maps = {total_concept: _instant_map(facts, total_concept)}
    for concept in part_concepts:
        maps[concept] = _instant_map(facts, concept)
    debt_day = date.fromisoformat(debt_end)
    dated = []
    for end in set().union(*(series.keys() for series in maps.values())):
        if abs((debt_day - date.fromisoformat(end)).days) > _LEASE_WINDOW_DAYS:
            continue
        has_split = all(end in maps[concept] for concept in part_concepts)
        has_other = end in maps[total_concept] or any(end in maps[concept] for concept in part_concepts)
        if has_split or has_other:
            dated.append(end)
    if not dated:
        return None
    # The latest filing wins. A quarter after the debt date is eligible, so an
    # older 10-K total is not kept once a newer 10-Q reports the liability.
    chosen = max(dated)
    if all(chosen in maps[concept] for concept in part_concepts):
        parts = [(concept, maps[concept][chosen]) for concept in part_concepts]
        return {
            "value": sum(fact["val"] for _, fact in parts),
            "method": " plus ".join(concept for concept, _fact in parts),
            "as_of": chosen,
            "components": [_fact(concept, fact, "USD") for concept, fact in parts],
        }
    if chosen in maps[total_concept]:
        fact = maps[total_concept][chosen]
        return {
            "value": fact["val"],
            "method": total_concept,
            "as_of": chosen,
            "components": [_fact(total_concept, fact, "USD")],
        }
    parts = [(concept, maps[concept][chosen]) for concept in part_concepts if chosen in maps[concept]]
    return {
        "value": sum(fact["val"] for _, fact in parts),
        "method": " plus ".join(concept for concept, _fact in parts),
        "as_of": chosen,
        "components": [_fact(concept, fact, "USD") for concept, fact in parts],
    }


def _fact(concept: str, item: dict, unit: str) -> dict:
    return {
        "value": item["val"],
        "unit": unit,
        "concept": concept,
        "source": f"SEC EDGAR companyfacts {concept}",
        "as_of": item.get("end"),
        "form": item.get("form"),
        "filed": item.get("filed"),
    }
