import json
import datetime
from unittest.mock import patch

import pytest

from bitcoin_bot import format_output, get_prices


def test_format_output_with_error():
    raw = {"USD": {"error": "timeout"}}
    out = format_output(raw)
    assert out["fecha"]
    assert out["hora"]
    assert isinstance(out["prices"], list)
    p = out["prices"][0]
    assert p["moneda"] == "USD"
    assert p["precio"] is None


@patch("bitcoin_bot._request_with_retries")
def test_get_prices_coingecko(mock_request):
    # Simulate CoinGecko response for BTC in USD
    mock_request.return_value = [
        {
            "id": "bitcoin",
            "symbol": "btc",
            "name": "Bitcoin",
            "current_price": 50000,
            "price_change_percentage_24h": -1.23,
            "market_cap": 1000000000,
            "total_volume": 123456789,
            "last_updated": datetime.datetime.utcnow().isoformat() + "Z",
        }
    ]

    res = get_prices(["USD"], source="coingecko")
    assert "USD" in res
    assert res["USD"]["current_price"] == 50000
