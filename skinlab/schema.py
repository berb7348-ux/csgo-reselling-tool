"""Load and validate research_data.json against the active schema file."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from skinlab.timeutil import is_z_timestamp

ROOT = Path(__file__).resolve().parents[1]
PROVISIONAL_SCHEMA_PATH = ROOT / "schema.provisional.json"
SHARED_SCHEMA_PATH = ROOT / "schema.json"


def active_schema_path() -> Path:
    if SHARED_SCHEMA_PATH.is_file():
        return SHARED_SCHEMA_PATH
    return PROVISIONAL_SCHEMA_PATH


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def validate_research_data(payload: dict[str, Any], schema: dict[str, Any] | None = None) -> list[str]:
    schema = schema or load_json(active_schema_path())
    validator = Draft202012Validator(schema)
    errors = [f"{'/'.join(str(p) for p in err.path)}: {err.message}" for err in validator.iter_errors(payload)]
    errors.extend(_contract_checks(payload))
    return errors


def _contract_checks(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    source_ids = [row["source_id"] for row in payload.get("sources", [])]
    item_ids = [row["item_id"] for row in payload.get("items", [])]
    observation_ids = [row["observation_id"] for row in payload.get("observations", [])]

    if len(source_ids) != len(set(source_ids)):
        errors.append("sources: source_id values must be unique")
    if len(item_ids) != len(set(item_ids)):
        errors.append("items: item_id values must be unique")
    if len(observation_ids) != len(set(observation_ids)):
        errors.append("observations: observation_id values must be unique")

    source_set = set(source_ids)
    item_set = set(item_ids)
    previous = None
    for obs in payload.get("observations", []):
        if obs.get("source_id") not in source_set:
            errors.append(f"{obs.get('observation_id')}: source_id is not declared")
        if obs.get("item_id") not in item_set:
            errors.append(f"{obs.get('observation_id')}: item_id is not declared")
        attribution = obs.get("attribution") or {}
        if attribution.get("source_id") != obs.get("source_id"):
            errors.append(f"{obs.get('observation_id')}: attribution.source_id must match source_id")
        if not is_z_timestamp(obs.get("observed_at", "")):
            errors.append(f"{obs.get('observation_id')}: observed_at must be UTC ending in Z")
        if previous and obs.get("observed_at", "") < previous:
            errors.append("observations: timestamps must be chronological")
        previous = obs.get("observed_at", previous)
        if obs.get("volume") is None and obs.get("volume_unit") not in (None,):
            # volume_unit may still describe the missing field; require null volume to stay null
            pass
        if "volume" not in obs:
            errors.append(f"{obs.get('observation_id')}: volume key is required (null if unavailable)")
        if obs.get("price_type") not in ("listing", "completed_transaction"):
            errors.append(f"{obs.get('observation_id')}: price_type must distinguish listing vs completed transaction")
        if obs.get("value_domain") not in ("cash_market", "steam_wallet"):
            errors.append(f"{obs.get('observation_id')}: value_domain must distinguish Steam Wallet vs cash market")
    if payload.get("currency") != "USD":
        errors.append("currency must be USD")
    if not is_z_timestamp(payload.get("generated_at", "")):
        errors.append("generated_at must be UTC ending in Z")
    return errors
