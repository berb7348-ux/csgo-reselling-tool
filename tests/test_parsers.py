from skinlab.sources.skinport import listing_observations, sale_observations
from skinlab.sources.steamcharts import history_records
from skinlab.sources.waxpeer import observations as waxpeer_observations


def test_skinport_listing_parser_uses_null_volume():
    rows = listing_observations(
        [
            {
                "market_hash_name": "AK-47 | Redline (Field-Tested)",
                "version": None,
                "currency": "USD",
                "min_price": 23.77,
                "median_price": 50.29,
                "mean_price": 157.78,
                "max_price": 18679.17,
                "suggested_price": 26.39,
                "quantity": 421,
                "updated_at": 1798151713,
            }
        ],
        {"AK-47 | Redline (Field-Tested)"},
        "2026-12-24T22:00:00Z",
    )
    assert rows
    assert all(row["price_type"] == "listing" for row in rows)
    assert all(row["volume"] is None for row in rows)
    assert all(row["value_domain"] == "cash_market" for row in rows)
    assert all(row["observed_at"].endswith("Z") for row in rows)


def test_skinport_sales_parser_keeps_reported_volume():
    rows = sale_observations(
        [
            {
                "market_hash_name": "Revolution Case",
                "version": None,
                "currency": "USD",
                "last_24_hours": {"min": 0.11, "max": 0.18, "avg": 0.15, "median": 0.18, "volume": 65},
                "last_7_days": {"min": 0.11, "max": 0.21, "avg": 0.16, "median": 0.18, "volume": 129},
                "last_30_days": {"min": 0.09, "max": 0.47, "avg": 0.13, "median": 0.12, "volume": 2833},
                "last_90_days": {"min": 0.09, "max": 1.44, "avg": 0.19, "median": 0.19, "volume": 6858},
            }
        ],
        {"Revolution Case"},
        "2026-12-24T22:00:00Z",
    )
    medians = [row for row in rows if row["price_statistic"] == "window_median_sale"]
    assert medians
    assert all(row["price_type"] == "completed_transaction" for row in rows)
    assert any(row["volume"] == 65 for row in medians)


def test_waxpeer_separates_cash_and_steam_wallet():
    rows = waxpeer_observations(
        [
            {
                "name": "AK-47 | Redline (Field-Tested)",
                "count": 1764,
                "min": 25103,
                "steam_price": 28940,
            }
        ],
        {"AK-47 | Redline (Field-Tested)"},
        "2026-12-24T22:00:00Z",
    )
    domains = {row["value_domain"] for row in rows}
    assert domains == {"cash_market", "steam_wallet"}
    cash = next(row for row in rows if row["value_domain"] == "cash_market")
    assert cash["price_usd"] == 25.103
    assert cash["volume"] is None


def test_steamcharts_history_is_chronological():
    history = history_records([[1341100800000, 1642], [1343779200000, 52261]])
    assert history[0]["observed_at"] < history[1]["observed_at"]
    assert history[0]["observed_at"].endswith("Z")
