"""Read-only HTTP helper with conservative timeouts and no credential handling."""

from __future__ import annotations

import gzip
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from skinlab.constants import USER_AGENT

try:
    import brotli
except ImportError:  # pragma: no cover
    brotli = None


class FetchError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        body: str = "",
        retry_after: float | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.body = body
        self.retry_after = retry_after


def fetch_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 45.0,
) -> Any:
    if params:
        query = urllib.parse.urlencode(params, doseq=True)
        url = f"{url}&{query}" if "?" in url else f"{url}?{query}"

    request_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if headers:
        request_headers.update(headers)

    request = urllib.request.Request(url, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            encoding = (response.headers.get("Content-Encoding") or "").lower()
            status = response.status
    except urllib.error.HTTPError as exc:
        body = exc.read()[:300]
        snippet = body.decode("utf-8", "replace") if body else ""
        retry_after = _retry_after_seconds(exc.headers.get("Retry-After") if exc.headers else None)
        raise FetchError(
            f"HTTP {exc.code} for {url}",
            status_code=exc.code,
            body=snippet,
            retry_after=retry_after,
        ) from exc
    except urllib.error.URLError as exc:
        raise FetchError(f"network error for {url}: {exc}") from exc

    content = _decode_body(raw, encoding, url)
    try:
        return json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FetchError(f"invalid JSON from {url}: {exc}", status_code=status) from exc


def _retry_after_seconds(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        return None


def _decode_body(raw: bytes, encoding: str, url: str) -> bytes:
    if encoding == "br" or (raw and raw[:1] not in (b"{", b"[", b" ", b"\n")):
        if encoding == "gzip" or raw[:2] == b"\x1f\x8b":
            return gzip.decompress(raw)
        if brotli is None:
            raise FetchError(f"compressed response from {url} but brotli is not installed")
        try:
            return brotli.decompress(raw)
        except Exception:
            if encoding == "br":
                raise FetchError(f"brotli decode failed for {url}")
            return raw
    if encoding == "gzip":
        return gzip.decompress(raw)
    return raw
