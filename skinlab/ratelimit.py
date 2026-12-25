"""Client-side pacing for documented public price endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from skinlab.constants import (
    REFRESH_MIN_INTERVAL_SECONDS,
    SKINPORT_MIN_INTERVAL_SECONDS,
    WAXPEER_MIN_INTERVAL_SECONDS,
)
from skinlab.timeutil import to_z, utc_now


class RefreshTooSoon(Exception):
    def __init__(self, message: str, retry_at: str, wait_seconds: float):
        super().__init__(message)
        self.retry_at = retry_at
        self.wait_seconds = wait_seconds


def parse_z(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def next_allowed_at(state: dict[str, Any], now: datetime | None = None) -> datetime:
    now = now or utc_now()
    candidates = [now]
    last_refresh = parse_z(state.get("last_refresh_at"))
    if last_refresh:
        candidates.append(last_refresh + timedelta(seconds=REFRESH_MIN_INTERVAL_SECONDS))
    last_skinport = parse_z(state.get("skinport_last_request_at"))
    if last_skinport:
        candidates.append(last_skinport + timedelta(seconds=SKINPORT_MIN_INTERVAL_SECONDS))
    last_waxpeer = parse_z(state.get("waxpeer_last_request_at"))
    if last_waxpeer:
        candidates.append(last_waxpeer + timedelta(seconds=WAXPEER_MIN_INTERVAL_SECONDS))
    blocked_until = parse_z(state.get("skinport_blocked_until"))
    if blocked_until:
        candidates.append(blocked_until)
    return max(candidates)


def assert_refresh_allowed(state: dict[str, Any], now: datetime | None = None) -> None:
    now = now or utc_now()
    allowed = next_allowed_at(state, now)
    if allowed > now:
        wait = (allowed - now).total_seconds()
        raise RefreshTooSoon(
            (
                "Refresh refused to respect public-source rate limits and cache windows. "
                f"Wait {int(wait)} seconds, until {to_z(allowed)}."
            ),
            retry_at=to_z(allowed),
            wait_seconds=wait,
        )


def mark_skinport_request(state: dict[str, Any], when: datetime | None = None) -> dict[str, Any]:
    stamp = to_z(when or utc_now())
    state["skinport_last_request_at"] = stamp
    return state


def mark_waxpeer_request(state: dict[str, Any], when: datetime | None = None) -> dict[str, Any]:
    stamp = to_z(when or utc_now())
    state["waxpeer_last_request_at"] = stamp
    return state


def mark_refresh(state: dict[str, Any], when: datetime | None = None) -> dict[str, Any]:
    stamp = to_z(when or utc_now())
    state["last_refresh_at"] = stamp
    return state


def mark_skinport_blocked(
    state: dict[str, Any],
    retry_after: float | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = now or utc_now()
    wait = retry_after if retry_after and retry_after > 0 else SKINPORT_MIN_INTERVAL_SECONDS
    # Skinport docs: a 429 extends the block; wait a full window with no requests.
    wait = max(wait, SKINPORT_MIN_INTERVAL_SECONDS)
    state["skinport_blocked_until"] = to_z(now + timedelta(seconds=wait))
    return state
