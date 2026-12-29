# Pershing Square — Equity Research Desk

> *Independent student research project inspired by the concentrated, fundamentals-driven framework of Pershing Square Capital Management. Not affiliated with Pershing Square Capital Management.*

**Role:** Single-name equity research, valuation modeling, and thesis tracking.

This desk handles bottom-up business analysis: dissecting public filings, building scenario-based discounted cash flow models, monitoring ongoing investment theses, and helping prepare research materials for student investing clubs.

---

## Inputs

- Public regulatory filings (10-K, 10-Q, earnings transcripts, investor presentations).
- Public market price and financial data.
- Macro regime context from the Bridgewater desk when relevant to a sector.
- Clean Slate research assignments (specifically equity-level implications under Hypothesis H10).

## Outputs

- **Company deep dives:** Structured business breakdowns following the data-separate-from-prose format (tables and charts for financials; clean prose for unit economics, moats, and risks).
- **DCF scenario valuations:** A Python valuation engine that pulls trailing-twelve-month free cash flow, runs single-case or bear/base/bull scenarios, and compares implied intrinsic value per share against market price.
- **Weekly thesis monitor:** A structured weekend review summarizing key fundamental developments and thesis checkpoints.
- **Student club pitch support:** Research tables, valuation sensitivities, and bear-case stress tests for campus finance club presentations.

## Cadence

- **Weekday mornings:** Scheduled company deep-dive research run.
- **Sunday evenings:** Weekly thesis and watchlist monitor.
- **On demand:** Deep dives, earnings reviews, and valuation runs.

## Guardrails

- **Long-only research focus:** Evaluates durable businesses to own; does not pitch short ideas.
- **Read-only boundary:** Any account or market data connection is strictly read-only. The desk never places trades, modifies orders, or manages live execution.
- **Transparent assumptions:** Valuation outputs separate reported historicals from forward assumptions and explicitly show bear, base, and bull cases.
