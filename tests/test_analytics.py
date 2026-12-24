from skinlab.analytics.anomalies import flag_series_anomalies, iqr_bounds
from skinlab.analytics.liquidity import liquidity_report
from skinlab.analytics.reliability import score_observation
from skinlab.analytics.sentiment import classify_text
from skinlab.analytics.supply import supply_change
from skinlab.analytics.volatility import realized_volatility, window_dispersion
from skinlab.ids import item_id
from skinlab.sources.bymykel import split_market_hash_name
from skinlab.sources.waxpeer import usd_from_waxpeer_int
from skinlab.timeutil import is_z_timestamp, to_z, utc_now


def test_realized_volatility_needs_history():
    short = realized_volatility([10.0, 11.0])
    assert short["insufficient_history"] is True
    long = realized_volatility([10.0, 11.0, 10.5, 12.0])
    assert long["insufficient_history"] is False
    assert long["log_return_stdev"] is not None
    assert long["n_returns"] == 3


def test_window_dispersion_null_when_missing():
    result = window_dispersion(10.0, None, 12.0)
    assert result["range_over_median"] is None


def test_supply_change_null_without_previous_snapshot():
    result = supply_change(None, 12)
    assert result["absolute_change"] is None
    assert result["relative_change"] is None


def test_supply_change_observed_delta():
    result = supply_change(10, 15)
    assert result["absolute_change"] == 5
    assert result["relative_change"] == 0.5


def test_iqr_flags_outlier():
    prices = [10, 10.2, 9.8, 10.1, 10.0, 40.0]
    flags = flag_series_anomalies(prices)
    assert any(flag["price"] == 40.0 for flag in flags)
    assert iqr_bounds([1, 2, 3]) is None


def test_sentiment_labels():
    assert classify_text("Congratulations to the champions")["label"] == "positive"
    assert classify_text("Server outage and downtime")["label"] == "negative"
    assert classify_text("Map pool notes")["label"] == "neutral"
    mixed = classify_text("Congratulations, but an outage occurred")
    assert mixed["label"] == "mixed"


def test_reliability_penalizes_missing_price():
    base = {
        "observation_id": "obs-1",
        "item_id": "item-x",
        "source_id": "skinport",
        "price_usd": 12.0,
        "price_type": "listing",
        "price_statistic": "lowest_listing",
        "volume": None,
        "value_domain": "cash_market",
        "attribution": {"endpoint": "https://api.skinport.com/v1/items"},
    }
    high = score_observation(base)
    missing = dict(base)
    missing["price_usd"] = None
    low = score_observation(missing)
    assert high["score"] > low["score"]


def test_liquidity_keeps_missing_volume_null():
    observations = [
        {
            "item_id": "item-ak",
            "price_type": "listing",
            "price_statistic": "lowest_listing",
            "value_domain": "cash_market",
            "price_usd": 20.0,
            "listing_quantity": 5,
            "volume": None,
        }
    ]
    report = liquidity_report(observations)[0]
    assert report["completed_sale_volume_7d"] is None
    assert report["volume_available"] is False


def test_ids_and_wear_split():
    assert item_id("AK-47 | Redline (Field-Tested)") == "item-ak-47-redline-field-tested"
    base, wear, stattrak, souvenir = split_market_hash_name("StatTrak™ AK-47 | Redline (Minimal Wear)")
    assert base == "AK-47 | Redline"
    assert wear == "Minimal Wear"
    assert stattrak is True
    assert souvenir is False


def test_waxpeer_price_scale():
    assert usd_from_waxpeer_int(25103) == 25.103
    assert usd_from_waxpeer_int(None) is None


def test_utc_z_helper():
    stamp = to_z(utc_now())
    assert is_z_timestamp(stamp)
    assert stamp.endswith("Z")
