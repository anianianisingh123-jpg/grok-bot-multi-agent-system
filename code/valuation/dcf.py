"""Deterministic discounted cash flow.

The latest reported free cash flow is year 0. It is not itself a future cash
flow. A single-stage case grows that base at one constant rate. A scenario can
instead fade the growth rate across the explicit years, or build free cash
flow from a margin on grown revenue. The terminal value at the end of year N
is a Gordon growth value on the following year's cash flow, using the terminal
growth rate, which is separate from the fade rate.
"""

from __future__ import annotations


def project_fcf(fcf0: float, growth_rate: float, years: int) -> list[float]:
    """Free cash flow at the end of each explicit year, starting at year 1."""
    return [fcf0 * (1 + growth_rate) ** year for year in range(1, years + 1)]


def terminal_value(fcf_n: float, terminal_growth: float, discount_rate: float) -> float:
    """Gordon growth value at the end of year N, using next year's cash flow."""
    if discount_rate <= terminal_growth:
        raise ValueError("discount rate must be greater than terminal growth")
    return fcf_n * (1 + terminal_growth) / (discount_rate - terminal_growth)


def fade_growth_rates(growth_rate: float, fade_growth: float, years: int) -> list[float]:
    """Growth rate applied to each explicit year, fading in a straight line.

    Year 1 uses `growth_rate`. Year N uses `fade_growth`. A one-year forecast
    has nowhere to fade, so it is rejected.
    """
    if years < 2:
        raise ValueError("A two-stage fade needs at least 2 years.")
    span = years - 1
    return [
        growth_rate + (fade_growth - growth_rate) * (year - 1) / span
        for year in range(1, years + 1)
    ]


def project_fading_fcf(
    fcf0: float,
    growth_rate: float,
    fade_growth: float,
    years: int,
) -> tuple[list[float], list[dict]]:
    """Free cash flow when the growth rate fades from the near-term rate.

    Each year's cash flow is the previous year's cash flow times one plus that
    year's growth rate. Year 0 is the reported base.
    """
    rates = fade_growth_rates(growth_rate, fade_growth, years)
    cash_flows = []
    details = []
    fcf = fcf0
    for rate in rates:
        fcf = fcf * (1 + rate)
        cash_flows.append(fcf)
        details.append({"growth_rate": rate})
    return cash_flows, details


def margin_path(start_margin: float, end_margin: float, years: int) -> list[float]:
    """Margin in each explicit year, in a straight line from start to end.

    Year 1 is the start margin. Year N is the end margin. One explicit year
    uses the start margin.
    """
    if years < 1:
        raise ValueError("years must be at least 1")
    if years == 1:
        return [start_margin]
    span = years - 1
    return [
        start_margin + (end_margin - start_margin) * (year - 1) / span
        for year in range(1, years + 1)
    ]


def project_margin_fcf(
    revenue0: float,
    revenue_growth: float,
    start_margin: float,
    end_margin: float,
    years: int,
) -> tuple[list[float], list[dict]]:
    """Free cash flow as a margin on revenue grown from the latest annual revenue.

    Revenue in year t is the latest annual revenue times (1 + revenue growth)
    to the power t. Free cash flow that year is that revenue times the margin
    for that year.
    """
    if years < 1:
        raise ValueError("years must be at least 1")
    margins = margin_path(start_margin, end_margin, years)
    cash_flows = []
    details = []
    for year, margin in enumerate(margins, start=1):
        revenue = revenue0 * (1 + revenue_growth) ** year
        cash_flows.append(revenue * margin)
        details.append({"revenue": revenue, "margin": margin})
    return cash_flows, details


def discount_cash_flows(
    cash_flows: list[float],
    *,
    discount_rate: float,
    terminal_growth: float,
    net_debt: float,
    shares: float,
    details: list[dict] | None = None,
) -> dict:
    """Discount an explicit free-cash-flow path and add a Gordon terminal value.

    Equity value is enterprise value minus net debt. Negative net debt is net
    cash and raises the equity value. `shares` must be a positive share count.
    The terminal value uses `terminal_growth` on the year after the path, not
    the growth rate that produced the last cash flow.
    """
    if len(cash_flows) < 1:
        raise ValueError("years must be at least 1")
    if details is not None and len(details) != len(cash_flows):
        raise ValueError("projection details must cover every explicit year")
    if not -1 < discount_rate:
        raise ValueError("discount rate must be greater than -100%")
    if shares <= 0:
        raise ValueError("shares outstanding must be positive")

    years = len(cash_flows)
    tv = terminal_value(cash_flows[-1], terminal_growth, discount_rate)
    projection = []
    enterprise_value = 0.0
    for year, fcf in enumerate(cash_flows, start=1):
        present = fcf / (1 + discount_rate) ** year
        enterprise_value += present
        row = {"year": year, "fcf": fcf, "present_value": present}
        if details is not None:
            row.update(details[year - 1])
        projection.append(row)

    terminal_present = tv / (1 + discount_rate) ** years
    enterprise_value += terminal_present
    equity_value = enterprise_value - net_debt
    per_share = equity_value / shares
    share_of_ev = None if enterprise_value == 0 else terminal_present / enterprise_value
    return {
        "projection": projection,
        "terminal_value": tv,
        "terminal_value_present_value": terminal_present,
        "terminal_value_share_of_ev": share_of_ev,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "intrinsic_value_per_share": per_share,
    }


def discounted_cash_flow(
    fcf0: float,
    *,
    growth_rate: float,
    years: int,
    discount_rate: float,
    terminal_growth: float,
    net_debt: float,
    shares: float,
) -> dict:
    """Enterprise value, equity value, and value per share from one FCF base.

    Years 1..N grow the reported free cash flow at one constant rate.
    """
    if years < 1:
        raise ValueError("years must be at least 1")
    cash_flows = project_fcf(fcf0, growth_rate, years)
    return discount_cash_flows(
        cash_flows,
        discount_rate=discount_rate,
        terminal_growth=terminal_growth,
        net_debt=net_debt,
        shares=shares,
    )


def upside_pct(intrinsic_per_share: float, market_price: float) -> float:
    """Percent upside of intrinsic value versus price. 10 means +10%."""
    if market_price <= 0:
        raise ValueError("market price must be positive")
    return (intrinsic_per_share / market_price - 1) * 100
