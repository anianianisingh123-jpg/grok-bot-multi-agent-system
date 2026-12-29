"""Latest daily close from Yahoo Finance via yfinance."""

from __future__ import annotations


def fetch_price(ticker: str) -> dict:
    """Return the last daily close, or an error dict. Does not raise for missing data."""
    symbol = ticker.strip().upper()
    try:
        import yfinance as yf
    except ImportError:
        return {
            "error": (
                "yfinance is not installed, so the market price could not be loaded. "
                "Install pershing-square/valuation/requirements.txt."
            )
        }
    try:
        history = yf.Ticker(symbol).history(period="10d", auto_adjust=True, timeout=20)
    except Exception as exc:  # yfinance raises several provider-specific errors
        return {"error": f"Could not load a market price for {symbol}: {exc.__class__.__name__}."}

    if history is None or getattr(history, "empty", True):
        return {"error": f"No recent market price was found for {symbol}."}
    close = history["Close"].dropna()
    if close.empty:
        return {"error": f"No recent market price was found for {symbol}."}
    as_of = close.index[-1]
    as_of_text = as_of.date().isoformat() if hasattr(as_of, "date") else str(as_of)[:10]
    return {
        "value": round(float(close.iloc[-1]), 4),
        "unit": "USD",
        "source": "yfinance last daily close",
        "as_of": as_of_text,
    }
