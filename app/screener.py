"""
Stock screener for the 50 biggest Indian companies (Nifty 50).

Company numbers come from Yahoo Finance and are gathered in the background,
kept in the database and refreshed twice a day, so a screen answers at once.
A number Yahoo does not provide is left blank, and a blank never passes a
filter that needs it.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import yfinance as yf

from . import store

log = logging.getLogger("finsuite.screener")

UNIVERSE = [
    "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY", "HINDUNILVR", "ITC", "SBIN", "BHARTIARTL", "KOTAKBANK",
    "LT", "AXISBANK", "ASIANPAINT", "MARUTI", "SUNPHARMA", "TITAN", "BAJFINANCE", "HCLTECH", "ULTRACEMCO", "NESTLEIND",
    "WIPRO", "NTPC", "POWERGRID", "ONGC", "M&M", "TATASTEEL", "JSWSTEEL", "ADANIENT", "ADANIPORTS", "COALINDIA",
    "TECHM", "BAJAJFINSV", "GRASIM", "HINDALCO", "DIVISLAB", "DRREDDY", "CIPLA", "EICHERMOT", "HEROMOTOCO", "BPCL",
    "BRITANNIA", "APOLLOHOSP", "INDUSINDBK", "SBILIFE", "HDFCLIFE", "TATACONSUM", "BAJAJ-AUTO", "SHRIRAMFIN", "TRENT", "TATAMOTORS",
]
REFRESH_AFTER = 12 * 3600
META_KEY = "screener_snapshot"

# name shown to the user -> (key in a row, what it means)
FILTERS = {
    "min_roe": ("roe", "min"), "max_pe": ("pe", "max"), "max_pb": ("pb", "max"),
    "max_debt_to_equity": ("debt_to_equity", "max"), "min_dividend_yield": ("dividend_yield", "min"),
    "min_margin": ("profit_margin", "min"), "min_revenue_growth": ("revenue_growth", "min"),
    "min_market_cap_cr": ("market_cap_cr", "min"),
}
PRESETS = {
    "quality": {"label": "Quality: high returns, low debt", "filters": {"min_roe": 15, "max_debt_to_equity": 0.5, "min_margin": 10}},
    "value": {"label": "Value: low price for what you get", "filters": {"max_pe": 20, "max_pb": 3}},
    "dividend": {"label": "Dividend: pays out regularly", "filters": {"min_dividend_yield": 2}},
    "growth": {"label": "Growth: sales growing fast", "filters": {"min_revenue_growth": 10, "min_roe": 12}},
    "low_debt": {"label": "Low debt: safer balance sheet", "filters": {"max_debt_to_equity": 0.3}},
}
SORTS = {"roe", "pe", "pb", "debt_to_equity", "dividend_yield", "profit_margin", "revenue_growth", "market_cap_cr", "from_high_pct", "price"}

_lock = threading.Lock()
_state: dict = {"rows": [], "updated": 0.0, "refreshing": False}
BACKGROUND = True                      # tests switch it off


def _num(x, scale: float = 1.0):
    try:
        if x is None:
            return None
        v = float(x) * scale
        return None if v != v else round(v, 2)      # NaN becomes blank
    except (TypeError, ValueError):
        return None


def _fetch_one(symbol: str) -> dict | None:
    try:
        info = yf.Ticker(f"{symbol}.NS").info
    except Exception as e:
        log.info("screener: %s failed (%s)", symbol, e)
        return None
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    if not price:
        return None
    high = info.get("fiftyTwoWeekHigh")
    return {
        "symbol": symbol, "name": info.get("shortName") or symbol, "sector": info.get("sector") or "Other", "price": _num(price),
        "pe": _num(info.get("trailingPE")), "pb": _num(info.get("priceToBook")), "roe": _num(info.get("returnOnEquity"), 100),
        "debt_to_equity": _num(info.get("debtToEquity"), 0.01), "dividend_yield": _num(info.get("dividendYield")),
        "profit_margin": _num(info.get("profitMargins"), 100), "revenue_growth": _num(info.get("revenueGrowth"), 100),
        "market_cap_cr": _num(info.get("marketCap"), 1e-7),
        "from_high_pct": _num((price - high) / high * 100) if high else None,
    }


def refresh() -> int:
    """Fetch every company again and save the result. Returns how many came back."""
    with _lock:
        if _state["refreshing"]:
            return 0
        _state["refreshing"] = True
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            rows = [r for r in pool.map(_fetch_one, UNIVERSE) if r]
        if rows:                                   # keep the old data if Yahoo gave nothing
            with _lock:
                _state.update(rows=rows, updated=time.time())
            try:
                store.meta_set(META_KEY, json.dumps({"rows": rows, "updated": _state["updated"]}))
            except Exception:
                log.exception("screener: could not save the snapshot")
        return len(rows)
    finally:
        with _lock:
            _state["refreshing"] = False


def _load_saved() -> None:
    try:
        saved = json.loads(store.meta_get(META_KEY) or "null")
    except Exception:
        saved = None
    if saved and saved.get("rows"):
        with _lock:
            _state.update(rows=saved["rows"], updated=saved["updated"])


def snapshot() -> dict:
    """Current data; starts a background refresh when it is missing or old."""
    if not _state["rows"]:
        _load_saved()
    stale = time.time() - _state["updated"] > REFRESH_AFTER
    if BACKGROUND and stale and not _state["refreshing"]:
        threading.Thread(target=refresh, daemon=True, name="screener-refresh").start()
    return {"rows": list(_state["rows"]), "updated": _state["updated"], "loading": _state["refreshing"] and not _state["rows"]}


def run_screen(filters: dict | None = None, preset: str | None = None, sector: str | None = None,
               sort_by: str = "market_cap_cr", descending: bool = True, limit: int = 50) -> dict:
    if preset and preset not in PRESETS:
        raise ValueError("unknown preset")
    chosen = dict(PRESETS[preset]["filters"]) if preset else {}
    chosen.update({k: v for k, v in (filters or {}).items() if v is not None})
    unknown = set(chosen) - set(FILTERS)
    if unknown:
        raise ValueError("unknown filter: " + ", ".join(sorted(unknown)))
    if sort_by not in SORTS:
        raise ValueError("cannot sort by " + sort_by)

    snap = snapshot()
    rows = snap["rows"]
    matches = []
    for r in rows:
        if sector and r["sector"] != sector:
            continue
        ok = True
        for name, bound in chosen.items():
            key, kind = FILTERS[name]
            v = r.get(key)
            if v is None or (kind == "min" and v < bound) or (kind == "max" and v > bound) or (key in ("pe", "pb") and v <= 0):
                ok = False
                break
        if ok:
            matches.append(r)
    matches.sort(key=lambda r: (r.get(sort_by) is None, -(r.get(sort_by) or 0) if descending else (r.get(sort_by) or 0)))
    return {"matches": matches[:limit], "count": len(matches), "universe": len(rows), "filters": chosen,
            "sectors": sorted({r["sector"] for r in rows}), "loading": snap["loading"],
            "updated": snap["updated"] or None,
            "note": "Numbers come from Yahoo Finance and can be a few days old or missing. A blank number never passes a filter. Learning aid only, not advice."}
