"""Python SDK client (`FeatureFlagClient`) with TTL caching and safe offline fallbacks."""

from __future__ import annotations

import time

import httpx


class FeatureFlagClient:
    """SDK for evaluating feature flags against the control-plane API with TTL caching."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        cache_ttl_sec: float = 5.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.cache_ttl_sec = max(0.0, cache_ttl_sec)
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=self.base_url, timeout=5.0)
        self._cache: dict[tuple[str, str, tuple[tuple[str, str], ...]], tuple[bool, float]] = {}

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def is_enabled(
        self,
        flag_key: str,
        user_id: str,
        attributes: dict[str, str] | None = None,
        default: bool = False,
    ) -> bool:
        """Evaluate `flag_key` for `user_id`; returns `default` if service is unreachable."""
        attrs = attributes or {}
        cache_key = (flag_key, user_id, tuple(sorted(attrs.items())))
        now = time.monotonic()
        if self.cache_ttl_sec > 0 and cache_key in self._cache:
            cached_val, expires_at = self._cache[cache_key]
            if now < expires_at:
                return cached_val

        try:
            resp = self._client.post(
                f"{self.base_url}/api/evaluate",
                json={"flag_key": flag_key, "user_id": user_id, "attributes": attrs},
            )
            resp.raise_for_status()
            enabled = bool(resp.json()["enabled"])
            if self.cache_ttl_sec > 0:
                self._cache[cache_key] = (enabled, now + self.cache_ttl_sec)
            return enabled
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            return default
