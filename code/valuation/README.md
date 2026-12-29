# Single-Company DCF Valuation Engine (`valuation`)

> *Real Python package used by my equity research desk (independent student project; not affiliated with Pershing Square Capital Management). Example tickers below (`MSFT`, `AAPL`) are neutral public examples.*

This package illustrates how the harness separates **agent judgment** from **deterministic math**: instead of asking an LLM to discount cash flows in prose, the equity desk calls this versioned Python engine to pull trailing-twelve-month free cash flow directly from SEC EDGAR XBRL (`companyfacts`), project cash flows across single or weighted bear/base/bull scenarios, and compare implied intrinsic value per share against market price.

## Modules

- `edgar.py` & `flows.py` — Pulls 10-K / 10-Q cash flow, revenue, debt, cash, and diluted share counts from SEC EDGAR XBRL and bridges trailing-twelve-month (TTM) free cash flow.
- `dcf.py` — Pure deterministic discounted cash flow math (explicit forecast, two-stage fade or revenue-margin path, Gordon growth terminal value, enterprise-to-equity bridge, terminal-share warning flag).
- `scenarios.py` — Multi-case bear/base/bull runner with optional JSON/YAML scenario files and probability-weighted blending.
- `market.py` & `engine.py` — Current market price lookup and structured JSON/text output formatting.
- `__main__.py` — Command-line entry point (`python3 -m valuation`).
- `tests/test_dcf.py` — Standalone `unittest` suite for the core DCF math (zero external dependencies).

## Quick Start

Run the core DCF unit tests with stock Python 3 (no extra packages required):

```bash
cd code
python3 -m unittest valuation/tests/test_dcf.py -v
python3 -m valuation --help
```

To run live valuations against SEC EDGAR and market prices, install `yfinance>=0.2.40` (and `PyYAML>=6` for YAML scenario files), set `EDGAR_USER_AGENT` per SEC fair-access guidelines, and run from `code/`:

```bash
export EDGAR_USER_AGENT="YourName you@example.com"
python3 -m valuation MSFT --json
python3 -m valuation AAPL --growth-rate 0.08 --years 7 --discount-rate 0.10 --terminal-growth 0.03 --json
python3 -m valuation MSFT --scenarios valuation/examples/scenarios.json --json
```

Default assumptions (`5%` growth, `9%` discount rate, `2.5%` terminal growth, `5` years) are explicit placeholders so a bare command runs—never a forecast.
