#!/usr/bin/env python3
"""bitcoin_bot.py

CLI single-file script to fetch BTC prices from CoinGecko and output JSON.

This module exposes a small command-line utility to fetch the spot price
of Bitcoin (BTC) in one or more fiat currencies using the CoinGecko API.
The output is a normalized JSON object containing a date, time and an
array of price entries with fields such as `precio`,
`variacion_24h_pct`, `market_cap`, `volume_24h` and `last_updated`.

Key behaviors:
- Network calls have a 10s timeout and a small retry/backoff strategy.
- A simple in-memory cache protects against frequent repeated calls
    (configurable TTL, default 60s).
- The script prints JSON to stdout and can optionally save it to a file.

Public API (functions):
- get_prices(currencies, source=DEFAULT_SOURCE)
- format_output(raw)
- save_json(data, path)
- cli(argv=None)

Note: This file is intentionally single-file to be easy to run and
embed in automation or cron jobs.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
import time
from typing import Any, Dict, List, Optional

import requests

# Configuration
DEFAULT_SOURCE = "coingecko"
COINGECKO_URL = "https://api.coingecko.com/api/v3"
TIMEOUT = 10
RETRIES = 2
BACKOFF_FACTOR = 0.5
CACHE_TTL = 60
USER_AGENT = "bitcoin_bot/1.0 (+https://github.com)"

# Simple in-memory cache: {key: (timestamp, value)}
_CACHE: Dict[str, Any] = {}


def _cache_get(key: str) -> Optional[Any]:
    rec = _CACHE.get(key)
    if not rec:
        return None
    ts, val = rec
    if time.time() - ts > CACHE_TTL:
        del _CACHE[key]
        return None
    return val


def _cache_set(key: str, value: Any) -> None:
    _CACHE[key] = (time.time(), value)


def _request_with_retries(url: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
    headers = {"User-Agent": USER_AGENT}
    attempt = 0
    while True:
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
            if resp.status_code >= 500 and attempt < RETRIES:
                attempt += 1
                time.sleep(BACKOFF_FACTOR * (2 ** (attempt - 1)))
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.RequestException as e:
            # For timeouts or server errors, retry a couple times
            if attempt < RETRIES and isinstance(e, (requests.exceptions.Timeout, requests.exceptions.ConnectionError)):
                attempt += 1
                time.sleep(BACKOFF_FACTOR * (2 ** (attempt - 1)))
                continue
            raise


def get_prices(currencies: List[str], source: str = DEFAULT_SOURCE) -> Dict[str, Any]:
    """Fetch BTC prices for the given currencies from the selected source.

    This function implements a simple wrapper around CoinGecko's
    `/coins/markets` endpoint. It normalizes the provided currencies to
    uppercase, uses a per-call cache to avoid repeated requests within
    `CACHE_TTL`, and returns a mapping `CURRENCY -> raw_api_data`.

    Args:
        currencies: List of ISO currency codes (e.g. ["USD", "ARS"]).
        source: Data source identifier (only 'coingecko' supported).

    Returns:
        Dict[str, Any]: A dict mapping currency code to the raw API
        response (or an error dict with key 'error').

    Raises:
        ValueError: If an unsupported source is requested.
    """
    if source != "coingecko":
        raise ValueError("Only 'coingecko' source is implemented by default")

    # Normalize currencies (uppercase)
    currencies = [c.upper() for c in currencies]
    key = "coingecko:btc:" + ",".join(currencies)
    cached = _cache_get(key)
    if cached is not None:
        return cached

    # Use /coins/markets endpoint which can return multiple currencies by vs_currency (one at a time)
    results: Dict[str, Any] = {}
    for cur in currencies:
        params = {
            "vs_currency": cur.lower(),
            "ids": "bitcoin",
            "order": "market_cap_desc",
            "per_page": 1,
            "page": 1,
            "sparkline": False,
            "price_change_percentage": "24h",
        }
        url = f"{COINGECKO_URL}/coins/markets"
        try:
            data = _request_with_retries(url, params=params)
        except Exception as e:
            # mark this currency as error
            results[cur] = {"error": str(e)}
            continue

        if not data:
            results[cur] = {"error": "no data"}
            continue

        # data is a list with one element
        item = data[0]
        results[cur] = item

    _cache_set(key, results)
    return results


def format_output(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize raw API response into the expected JSON structure.

    The returned structure contains the keys `fecha` (YYYY-MM-DD),
    `hora` (HH:MM:SS) and `prices` (a list of normalized price objects).

    The function is tolerant to error entries in `raw` (a currency may
    contain an `error` entry) and will include an object with `precio`
    and related numeric fields set to `None` while preserving the
    original `error` message.
    """
    now = datetime.datetime.utcnow()
    fecha = now.strftime("%Y-%m-%d")
    hora = now.strftime("%H:%M:%S")

    prices = []
    for moneda, value in raw.items():
        if isinstance(value, dict) and value.get("error"):
            prices.append(
                {
                    "symbol": "BTC",
                    "moneda": moneda,
                    "precio": None,
                    "variacion_24h_pct": None,
                    "market_cap": None,
                    "volume_24h": None,
                    "last_updated": None,
                    "source": DEFAULT_SOURCE,
                    "error": value.get("error"),
                }
            )
            continue

        # Extract fields from CoinGecko response
        precio = value.get("current_price")
        variacion = None
        # CoinGecko returns price_change_percentage_24h
        if value.get("price_change_percentage_24h") is not None:
            variacion = float(round(value.get("price_change_percentage_24h"), 6))
        market_cap = value.get("market_cap")
        volume = value.get("total_volume")
        last = value.get("last_updated") or value.get("last_updated_at")

        # Ensure ISO8601 Z suffix and UTC: CoinGecko already returns ISO strings with Z or offset
        last_iso = None
        if last:
            try:
                # Try to parse and then reformat to UTC Z
                parsed = datetime.datetime.fromisoformat(last.replace("Z", "+00:00"))
                last_iso = parsed.astimezone(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
            except Exception:
                last_iso = last

        prices.append(
            {
                "symbol": "BTC",
                "moneda": moneda,
                "precio": precio,
                "variacion_24h_pct": variacion,
                "market_cap": market_cap,
                "volume_24h": volume,
                "last_updated": last_iso,
                "source": DEFAULT_SOURCE,
            }
        )

    output = {"fecha": fecha, "hora": hora, "prices": prices}
    return output


def save_json(data: Dict[str, Any], path: str) -> None:
    """Save the provided data as pretty-printed JSON to `path`.

    Args:
        data: JSON-serializable dictionary to save.
        path: Filesystem path to write the JSON file.
    """
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def cli(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint.

    Parses command-line arguments, fetches price data, formats the
    output and either prints it to stdout or saves it to a file.

    Args:
        argv: Optional list of arguments (for testing). If None, uses
              the arguments from the environment (sys.argv).

    Returns:
        int: Exit code (0 on success, non-zero on error).
    """
    global CACHE_TTL

    parser = argparse.ArgumentParser(description="bitcoin_bot: get BTC prices in multiple currencies")
    parser.add_argument("--currencies", "-c", nargs="+", default=["USD"], help="Currencies to fetch (ISO codes)")
    parser.add_argument("--save", action="store_true", help="Save output to file")
    parser.add_argument("--outfile", type=str, help="Output file path (optional)")
    parser.add_argument("--cache-seconds", type=int, default=CACHE_TTL, help="Cache TTL in seconds")
    parser.add_argument("--source", choices=["coingecko"], default=DEFAULT_SOURCE, help="Data source")
    parser.add_argument("--no-print", action="store_true", help="Do not print JSON to stdout")

    args = parser.parse_args(argv)

    CACHE_TTL = args.cache_seconds

    try:
        raw = get_prices(args.currencies, source=args.source)
    except Exception as e:
        err = {"error": f"Failed to fetch prices: {e}"}
        print(json.dumps(err, ensure_ascii=False))
        return 2

    out = format_output(raw)

    if args.save:
        if args.outfile:
            outpath = args.outfile
        else:
            now = datetime.datetime.utcnow().strftime("%Y-%m-%d_%H%M")
            outpath = f"btc_prices_{now}.json"
        try:
            save_json(out, outpath)
        except Exception as e:
            print(json.dumps({"error": f"Failed to save file: {e}"}, ensure_ascii=False))
            return 2

    if not args.no_print:
        print(json.dumps(out, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    exit_code = cli()
    sys.exit(exit_code)
