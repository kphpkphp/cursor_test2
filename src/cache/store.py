import asyncio
import time
from typing import Any


class TTLCodeStore:
    """Async TTL cache with atomic GET, SET, DELETE, verify_and_delete, incr_retry_count."""

    def __init__(self, maxsize: int = 1024, default_ttl_seconds: int = 300):
        self._data: dict[str, tuple[dict[str, Any], float]] = {}
        self._maxsize = maxsize
        self._default_ttl = default_ttl_seconds
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> dict[str, Any] | None:
        async with self._lock:
            self._evict_expired()
            if key not in self._data:
                return None
            val, expiry = self._data[key]
            if time.time() >= expiry:
                del self._data[key]
                return None
            return val.copy()

    async def set(
        self,
        key: str,
        value: dict[str, Any],
        ttl_seconds: int | None = None,
    ) -> None:
        ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
        expiry = time.time() + ttl if ttl > 0 else 0
        async with self._lock:
            self._evict_expired()
            if len(self._data) >= self._maxsize and key not in self._data:
                self._evict_one()
            self._data[key] = (value.copy(), expiry)

    async def delete(self, key: str) -> None:
        async with self._lock:
            self._data.pop(key, None)

    async def verify_and_delete(self, key: str, expected_code: str) -> bool:
        async with self._lock:
            self._evict_expired()
            if key not in self._data:
                return False
            val, expiry = self._data[key]
            if time.time() >= expiry:
                del self._data[key]
                return False
            if val.get("code") != expected_code:
                return False
            del self._data[key]
            return True

    async def incr_retry_count(self, key: str) -> int | None:
        async with self._lock:
            self._evict_expired()
            if key not in self._data:
                return None
            val, expiry = self._data[key]
            if time.time() >= expiry:
                del self._data[key]
                return None
            val["retry_count"] = val.get("retry_count", 0) + 1
            self._data[key] = (val, expiry)
            return val["retry_count"]

    def _evict_expired(self) -> None:
        now = time.time()
        to_del = [k for k, (_, ex) in self._data.items() if ex > 0 and now >= ex]
        for k in to_del:
            del self._data[k]

    def _evict_one(self) -> None:
        if not self._data:
            return
        k = next(iter(self._data))
        del self._data[k]
