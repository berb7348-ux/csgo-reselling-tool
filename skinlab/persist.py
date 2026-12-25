"""Persist the latest live-price snapshot and a short refresh history."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

from skinlab.constants import LIVE_HISTORY_LIMIT

ROOT = Path(__file__).resolve().parents[1]
LIVE_DIR = ROOT / "data" / "live"
LATEST_PATH = LIVE_DIR / "latest.json"
LATEST_GZ_PATH = LIVE_DIR / "latest.json.gz"
HISTORY_DIR = LIVE_DIR / "history"
STATE_PATH = LIVE_DIR / "state.json"
CACHE_DIR = ROOT / "data" / "cache" / "bymykel"


def ensure_dirs() -> None:
    LIVE_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, payload: Any, *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(payload, ensure_ascii=True, separators=(",", ":")) + "\n"
    else:
        text = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    path.write_text(text, encoding="utf-8")


def write_gzip_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, ensure_ascii=True, separators=(",", ":")) + "\n").encode("utf-8")
    with gzip.open(path, "wb") as handle:
        handle.write(raw)


def load_gzip_json(path: Path) -> Any:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {}
    payload = load_json(STATE_PATH)
    return payload if isinstance(payload, dict) else {}


def save_state(state: dict[str, Any]) -> None:
    ensure_dirs()
    write_json(STATE_PATH, state)


def load_latest() -> dict[str, Any] | None:
    if LATEST_PATH.exists():
        payload = load_json(LATEST_PATH)
        return payload if isinstance(payload, dict) else None
    if LATEST_GZ_PATH.exists():
        payload = load_gzip_json(LATEST_GZ_PATH)
        return payload if isinstance(payload, dict) else None
    return None


def persist_snapshot(snapshot: dict[str, Any], history_limit: int = LIVE_HISTORY_LIMIT) -> Path:
    ensure_dirs()
    write_json(LATEST_PATH, snapshot, compact=True)
    write_gzip_json(LATEST_GZ_PATH, snapshot)
    stamp = str(snapshot.get("generated_at") or "unknown").replace(":", "")
    history_path = HISTORY_DIR / f"{stamp}.json.gz"
    write_gzip_json(history_path, snapshot)
    _prune_history(history_limit)
    return LATEST_GZ_PATH


def history_files() -> list[Path]:
    if not HISTORY_DIR.exists():
        return []
    return sorted(HISTORY_DIR.glob("*.json.gz"))


def _prune_history(history_limit: int) -> None:
    files = history_files()
    extra = len(files) - history_limit
    for path in files[: max(0, extra)]:
        path.unlink()
