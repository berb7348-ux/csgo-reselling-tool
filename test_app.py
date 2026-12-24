import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
import main
from demo import demo
from adapter import validate
from analytics import simulate, series


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        main.db, "engine", create_engine("sqlite:///" + str(tmp_path / "test.db"))
    )
    with TestClient(main.app) as c:
        yield c


def test_exchange(client):
    d = demo()
    d["items"] = d["items"][:1]
    with client.websocket_connect("/ws") as ws:
        assert client.post("/api/import", json=d).status_code == 200
        assert ws.receive_text() == "refresh"
    saved = client.get("/api/export").json()
    assert saved == validate(d)
    d["items"][0]["observations"] *= 2
    assert client.post("/api/import", json=d).status_code == 422
    assert client.get("/api/export").json() == saved


@pytest.mark.parametrize(
    "key,value",
    [
        ("source_id", "invalid"),
        ("timestamp", "2025-01-01T11:00:00+03:00"),
        ("price_usd", 0),
        ("volume", -1),
        ("venue", "x"),
        ("price_type", "x"),
    ],
)
def test_invalid(key, value):
    d = demo()
    d["items"][0]["observations"][0][key] = value
    with pytest.raises(ValueError):
        validate(d)


def test_separation():
    d = demo()
    d["items"] = d["items"][:1]
    a, b, *rest = d["items"][0]["observations"]
    a.update(venue="wallet", price_type="listing", volume=None)
    b.update(venue="cash", price_type="sale")
    rows = list(series(validate(d)))
    assert len(rows) == 3
    assert rows[-1]["bars"][0]["volume"] is None


def test_delay():
    bars = [dict(close=x, sma=10, time=i) for i, x in enumerate([11, 9, 15, 18])]
    result = simulate(bars, 100, 0.01, 2, "trend")
    assert [x["time"] for x in result["orders"]] == [2, 3]
    assert result["pnl"] == pytest.approx(6 * (18 * 0.99 - 15 * 1.01))
    bars[-1]["close"] = 1
    assert simulate(bars, 100, 0.01, 2, "trend")["curve"][:-1] == result["curve"][:-1]


def test_api(client):
    d = client.get("/api/data").json()
    assert d["mode"] == "synthetic"
    r = d["rows"][0]
    args = dict(
        item=r["id"], group=r["group"], capital=1000, fee=1, delay=1, strategy="hold"
    )
    res = client.post("/api/run", json=args).json()
    assert res["orders"][0]["time"] == r["bars"][1]["time"]
    args["delay"] = 0
    assert client.post("/api/run", json=args).status_code == 422
