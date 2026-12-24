"""Exercise both price isolation and non-destructive research previews."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

import main
import research


@pytest.fixture
def snapshot():
    return json.loads(research.SNAPSHOT.read_bytes())


def sample(data):
    skin = next(i for i in data["items"] if i["item_kind"] == "skin")
    return next(
        o
        for o in data["observations"]
        if o["item_id"] == skin["item_id"]
        and o["price_statistic"] == "window_median_sale"
        and o["window"] == "last_7_days"
    )


def prices(snapshot):
    return research.summarize(json.dumps(snapshot).encode())["skins"][0]["prices"]


def test_separate_statistics(snapshot):
    sale = sample(snapshot)
    result = prices(snapshot)
    assert result["7d"]["usd"] == sale["price_usd"]
    assert result["7d"]["volume"] == sale["volume"]
    assert result["7d"]["retrieved"] == sale["attribution"]["retrieved_at"]
    assert set(result) == {"24h", "7d", "30d", "90d", "minimum", "wallet", "ask"}
    assert result["wallet"]["source"] == "waxpeer"
    assert result["ask"]["source"] == "skinport"
    assert result["wallet"]["volume"] is None
    assert result["wallet"]["usd"] != result["minimum"]["usd"]


def test_no_fallback_to_an_ask_or_different_window(snapshot):
    sale = sample(snapshot)
    sale.update(price_usd=None, volume=None, volume_unit=None)
    result = prices(snapshot)
    assert result["7d"]["usd"] is None and result["7d"]["volume"] is None
    assert result["ask"]["usd"] and result["30d"]["usd"]


def test_no_sale_price_for_empty_window(snapshot):
    sample(snapshot)["volume"] = 0
    assert prices(snapshot)["7d"]["usd"] is None


def test_no_mixing_wallet_and_cash(snapshot):
    sample(snapshot)["value_domain"] = "steam_wallet"
    assert "7d" not in prices(snapshot)


def test_duplicate_statistic(snapshot):
    sale = sample(snapshot)
    snapshot["observations"].insert(
        snapshot["observations"].index(sale), dict(sale, observation_id="duplicate")
    )
    with pytest.raises(ValueError, match="duplicate"):
        prices(snapshot)


@pytest.mark.parametrize(
    "update",
    [
        {"price_usd": -1},
        {"volume": 2.5},
        {"volume_unit": "listings"},
        {"observed_at": "2030-02-30T11:00:00Z"},
        {"source_id": "unknown-source"},
    ],
)
def test_invalid_prices(snapshot, update):
    sample(snapshot).update(update)
    with pytest.raises(ValueError):
        prices(snapshot)


def test_preview_never_replaces_archive(snapshot, tmp_path, monkeypatch):
    monkeypatch.setattr(
        main.db, "engine", create_engine("sqlite:///" + str(tmp_path / "archive.db"))
    )
    with TestClient(main.app) as client:
        before = client.get("/api/export").json()
        baseline = client.get("/api/research").json()
        assert len(baseline["skins"]) == sum(
            i["item_kind"] == "skin" for i in snapshot["items"]
        )
        sample(snapshot)["price_usd"] = None
        preview = client.post("/api/research", json=snapshot)
        assert preview.status_code == 200 and preview.json() != baseline
        for broken in [
            before,
            [],
            {"observations": [None]},
            {**snapshot, "currency": "EUR"},
        ]:
            assert client.post("/api/research", json=broken).status_code == 422
        assert client.post("/api/import", json=snapshot).status_code == 422
        assert client.get("/api/export").json() == before
        assert client.get("/api/research").json() == baseline
