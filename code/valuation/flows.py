"""Turn year-to-date XBRL cash flows into a trailing twelve months.

A 10-Q cash-flow fact is the year to date, not the quarter. The quarter is the
year-to-date figure minus the prior year-to-date figure. The trailing twelve
months is the last fiscal year, plus the current year to date, minus the
year-to-date figure from the same point last year.
"""

from __future__ import annotations

from datetime import date, timedelta

FLOW_FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "20-F/A", "40-F", "40-F/A"}


def collect_flows(facts: dict, concept: str, unit: str = "USD") -> list[dict]:
    """One fact per period, keeping the latest filing when a period is repeated."""
    node = ((facts.get("us-gaap") or {}).get(concept) or {})
    units = node.get("units") or {}
    rows = list(units.get(unit) or [])
    if unit == "shares" and not rows:
        rows = list(units.get("pure") or [])
    chosen: dict[tuple[str, str], dict] = {}
    for item in rows:
        if item.get("form") not in FLOW_FORMS or item.get("val") is None:
            continue
        start, end = item.get("start"), item.get("end")
        if not start or not end:
            continue
        length = _days(start, end)
        span = _span(length)
        if span is None:
            continue
        key = (start, end)
        current = chosen.get(key)
        if current is None or (item.get("filed") or "") >= current["filed"]:
            chosen[key] = {
                "start": start,
                "end": end,
                "val": item["val"],
                "days": length,
                "span": span,
                "form": item.get("form"),
                "fp": item.get("fp"),
                "filed": item.get("filed") or "",
                "concept": concept,
            }
    return list(chosen.values())


def trailing_total(series: list[dict]) -> dict | None:
    """Trailing total for one flow series, or the fiscal year when that is all there is.

    `fallback` is true only when a newer quarterly filing exists and the
    trailing twelve months still cannot be built.
    """
    annuals = [item for item in series if item["span"] == 4]
    if not annuals:
        return None
    annuals.sort(key=lambda item: (item["end"], item["filed"]))
    annual = annuals[-1]
    later = [
        item
        for item in series
        if item["end"] > annual["end"] and item["span"] in {1, 2, 3}
    ]
    fiscal_year = _window(annual, "fiscal_year", fallback=False, quarters=None, anchor=annual, current=None, prior=None)
    if not later:
        return fiscal_year

    later.sort(key=lambda item: (item["end"], item["span"], item["filed"]))
    current = later[-1]
    gap = _days(annual["end"], current["start"])
    if not 0 <= gap <= 14:
        return _fallback(annual, "the latest quarter does not start the new fiscal year")
    prior = _prior_year_to_date(series, annual, current)
    if prior is None:
        return _fallback(annual, "the prior-year year-to-date figure is missing")

    value = annual["val"] + current["val"] - prior["val"]
    quarters = _four_quarters(series, annual, current)
    start = _shift(prior["end"], 1)
    return {
        "basis": "trailing_twelve_months",
        "fallback": False,
        "fallback_reason": None,
        "value": value,
        "as_of": current["end"],
        "period_start": start,
        "form": current["form"],
        "filed": current["filed"],
        "span": current["span"],
        "quarters": quarters,
        "anchor": annual,
        "current": current,
        "prior": prior,
    }


def _window(annual, basis, fallback, quarters, anchor, current, prior, reason=None):
    return {
        "basis": basis,
        "fallback": fallback,
        "fallback_reason": reason,
        "value": annual["val"],
        "as_of": annual["end"],
        "period_start": annual["start"],
        "form": annual["form"],
        "filed": annual["filed"],
        "span": 4,
        "quarters": quarters,
        "anchor": anchor,
        "current": current,
        "prior": prior,
    }


def _fallback(annual: dict, reason: str) -> dict:
    return _window(annual, "fiscal_year", True, None, annual, None, None, reason)


def _prior_year_to_date(series: list[dict], annual: dict, current: dict) -> dict | None:
    candidates = [
        item
        for item in series
        if item["span"] == current["span"]
        and item["end"] <= annual["end"]
        and abs(_days(item["start"], annual["start"])) <= 7
    ]
    if not candidates:
        return None
    target = _shift(current["end"], -365)
    closest = min(abs(_days(item["end"], target)) for item in candidates)
    if closest > 45:
        return None
    near = [item for item in candidates if abs(_days(item["end"], target)) == closest]
    near.sort(key=lambda item: item["filed"])
    return near[-1]


def _four_quarters(series: list[dict], annual: dict, current: dict) -> list[dict] | None:
    """The four quarters inside the trailing window, each derived from year-to-date totals."""
    prior_by = {
        item["span"]: item
        for item in series
        if abs(_days(item["start"], annual["start"])) <= 7 and item["end"] <= annual["end"]
    }
    current_by = {
        item["span"]: item
        for item in series
        if abs(_days(item["start"], current["start"])) <= 7 and item["end"] <= current["end"]
    }
    prior_by[4] = annual
    derived: dict[int, dict] = {}
    if 1 in prior_by:
        derived[1] = _quarter_from_ytd(None, prior_by[1])
    if 1 in prior_by and 2 in prior_by:
        derived[2] = _quarter_from_ytd(prior_by[1], prior_by[2])
    if 2 in prior_by and 3 in prior_by:
        derived[3] = _quarter_from_ytd(prior_by[2], prior_by[3])
    if 3 in prior_by:
        derived[4] = _quarter_from_ytd(prior_by[3], annual)
    current_derived: dict[int, dict] = {}
    if 1 in current_by:
        current_derived[1] = _quarter_from_ytd(None, current_by[1])
    if 1 in current_by and 2 in current_by:
        current_derived[2] = _quarter_from_ytd(current_by[1], current_by[2])
    if 2 in current_by and 3 in current_by:
        current_derived[3] = _quarter_from_ytd(current_by[2], current_by[3])

    ordered = []
    span = current["span"]
    for quarter in range(span + 1, 5):
        if quarter not in derived:
            return None
        ordered.append(derived[quarter])
    for quarter in range(1, span + 1):
        if quarter not in current_derived:
            return None
        ordered.append(current_derived[quarter])
    return ordered


def _quarter_from_ytd(previous: dict | None, current: dict) -> dict:
    if previous is None:
        value = current["val"]
        start = current["start"]
    else:
        value = current["val"] - previous["val"]
        start = _shift(previous["end"], 1)
    return {"start": start, "end": current["end"], "value": value}


def diluted_average(share_series: list[dict], window: dict) -> dict | None:
    """Diluted weighted average for the same window as the cash flow, if it can be built."""
    if window["basis"] == "trailing_twelve_months" and window.get("current") and window.get("prior"):
        annual = _same_period(share_series, window["anchor"])
        prior = _same_period(share_series, window["prior"])
        current = _same_period(share_series, window["current"])
        if annual and prior and current:
            denominator = annual["days"] - prior["days"] + current["days"]
            if denominator > 0:
                numerator = (
                    annual["val"] * annual["days"]
                    - prior["val"] * prior["days"]
                    + current["val"] * current["days"]
                )
                return {
                    "value": numerator / denominator,
                    "basis": "ttm_diluted_weighted_average",
                    "as_of": window["as_of"],
                    "period_start": window["period_start"],
                    "form": current["form"],
                    "filed": current["filed"],
                    "concept": annual["concept"],
                }
        return None
    matched = _same_period(share_series, window["anchor"])
    if matched is None:
        return None
    return {
        "value": matched["val"],
        "basis": "fiscal_year_diluted_weighted_average",
        "as_of": matched["end"],
        "period_start": matched["start"],
        "form": matched["form"],
        "filed": matched["filed"],
        "concept": matched["concept"],
    }


def latest_diluted(share_series: list[dict]) -> dict | None:
    if not share_series:
        return None
    share_series = sorted(share_series, key=lambda item: (item["end"], -item["days"], item["filed"]))
    latest = share_series[-1]
    return {
        "value": latest["val"],
        "basis": "latest_diluted_weighted_average",
        "as_of": latest["end"],
        "period_start": latest["start"],
        "form": latest["form"],
        "filed": latest["filed"],
        "concept": latest["concept"],
    }


def _same_period(series: list[dict], target: dict | None) -> dict | None:
    if target is None:
        return None
    matches = [
        item
        for item in series
        if abs(_days(item["start"], target["start"])) <= 7 and abs(_days(item["end"], target["end"])) <= 7
    ]
    if not matches:
        return None
    matches.sort(key=lambda item: item["filed"])
    return matches[-1]


def _span(days: int) -> int | None:
    if 75 <= days <= 115:
        return 1
    if 155 <= days <= 210:
        return 2
    if 240 <= days <= 310:
        return 3
    if 330 <= days <= 380:
        return 4
    return None


def _days(start: str, end: str) -> int:
    return (date.fromisoformat(end) - date.fromisoformat(start)).days


def _shift(day: str, days: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()
