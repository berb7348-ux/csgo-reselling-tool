import json, math
from pathlib import Path
from datetime import datetime
from jsonschema import Draft202012Validator, FormatChecker

validator = Draft202012Validator(
    json.loads(Path(__file__).with_name("schema.json").read_text()),
    format_checker=FormatChecker(),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def utc(s):
    d = datetime.fromisoformat(s)
    require(
        d.utcoffset() is not None and not d.utcoffset().total_seconds(), "UTC required"
    )
    return d.isoformat(timespec="microseconds")


def validate(data):
    error = next(validator.iter_errors(data), None)
    if error:
        raise ValueError(f"Invalid {error.validator} at {error.json_path}")
    utc(data["generated_at"])
    sources = set()
    for s in data["sources"]:
        utc(s["retrieved_at"])
        require(
            s["id"].strip() and s["id"] not in sources, "Invalid or duplicate source"
        )
        sources.add(s["id"])
    ids = set()
    for item in data["items"]:
        require(
            item["id"].strip() and item["id"] not in ids, "Invalid or duplicate item"
        )
        ids.add(item["id"])
        for key in ["collection", "wear", "rarity"]:
            require(isinstance(item.get(key, ""), str), "Invalid " + key)
        f = item.get("float_value")
        require(f is None or type(f) in (int, float) and 0 <= f <= 1, "Invalid float")
        seen = set()
        for o in item["observations"]:
            require(o["source_id"] in sources, "Unknown source")
            require(
                math.isfinite(o["price_usd"]) and 1e-8 <= o["price_usd"] <= 1e12,
                "Price outside supported range",
            )
            require(o["volume"] is None or o["volume"] < 2**53, "Volume too large")
            require(
                o.setdefault("price_type", "unknown") in ("listing", "sale", "unknown"),
                "Invalid price type",
            )
            require(
                o.setdefault("venue", "unknown") in ("wallet", "cash", "unknown"),
                "Invalid venue",
            )
            key = (utc(o["timestamp"]), o["source_id"], o["price_type"], o["venue"])
            require(key not in seen, "Duplicate observation")
            seen.add(key)
        item["observations"].sort(key=lambda o: utc(o["timestamp"]))
    return data
