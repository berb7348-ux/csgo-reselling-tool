import json
from pathlib import Path

from skinlab.schema import active_schema_path, load_json, validate_research_data

ROOT = Path(__file__).resolve().parents[1]


def test_provisional_schema_is_labeled():
    schema = load_json(ROOT / "schema.provisional.json")
    assert "PROVISIONAL" in schema["description"]
    assert schema["properties"]["schema_status"]["const"] == "provisional"
    assert active_schema_path() == ROOT / "schema.provisional.json"
    archive_path = ROOT / "schema.json"
    if archive_path.exists():
        archive = load_json(archive_path)
        assert "mode" in archive["required"]
        assert "observations" in schema["required"]
        assert validate_research_data(load_json(ROOT / "research_data.json"), archive)
    else:
        assert "observations" in schema["required"]


def test_research_data_validates_and_meets_contract():
    payload = load_json(ROOT / "research_data.json")
    errors = validate_research_data(payload)
    assert errors == [], errors
    assert payload["currency"] == "USD"
    assert payload["schema_version"] == "1.0"
    assert payload["schema_status"] == "provisional"
    assert payload["generated_at"].endswith("Z")

    source_ids = [row["source_id"] for row in payload["sources"]]
    item_ids = [row["item_id"] for row in payload["items"]]
    observation_ids = [row["observation_id"] for row in payload["observations"]]
    assert len(source_ids) == len(set(source_ids))
    assert len(item_ids) == len(set(item_ids))
    assert len(observation_ids) == len(set(observation_ids))

    previous = ""
    domains = set()
    price_types = set()
    for obs in payload["observations"]:
        assert obs["source_id"] in source_ids
        assert obs["item_id"] in item_ids
        assert obs["observed_at"].endswith("Z")
        assert obs["observed_at"] >= previous
        previous = obs["observed_at"]
        assert "volume" in obs
        assert obs["attribution"]["source_id"] == obs["source_id"]
        domains.add(obs["value_domain"])
        price_types.add(obs["price_type"])
        if obs["price_type"] == "listing":
            assert obs["volume"] is None
    assert "listing" in price_types
    assert "completed_transaction" in price_types
    assert "cash_market" in domains
    assert "steam_wallet" in domains


def test_no_fabricated_gap_fill():
    payload = json.loads((ROOT / "research_data.json").read_text(encoding="utf-8"))
    used = {row["source_id"] for row in payload["sources"] if row["used_in_export"]}
    observed_sources = {row["source_id"] for row in payload["observations"]}
    assert observed_sources <= used
    gap_sources = {row.get("source_id") for row in payload["data_gaps"]}
    assert "steam_community_market" in gap_sources
    assert "reddit" in gap_sources
    for obs in payload["observations"]:
        assert obs["source_id"] not in {"csfloat", "buff163", "dmarket", "bitskins", "reddit", "steam_community_market"}
