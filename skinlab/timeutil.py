"""UTC timestamp helpers. Export timestamps always end in Z."""

from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def to_z(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_unix_seconds(value: int | float) -> str:
    return to_z(datetime.fromtimestamp(float(value), tz=timezone.utc))


def from_unix_millis(value: int | float) -> str:
    return to_z(datetime.fromtimestamp(float(value) / 1000.0, tz=timezone.utc))


def is_z_timestamp(value: str) -> bool:
    if not isinstance(value, str) or not value.endswith("Z"):
        return False
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return True
