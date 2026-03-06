import asyncio
import pytest
from cache.store import TTLCodeStore


@pytest.fixture
def store():
    return TTLCodeStore(maxsize=1000, default_ttl_seconds=60)


@pytest.mark.asyncio
async def test_set_and_get(store):
    await store.set("k1", {"code": "1234", "retry_count": 0})
    val = await store.get("k1")
    assert val == {"code": "1234", "retry_count": 0}


@pytest.mark.asyncio
async def test_get_missing_returns_none(store):
    assert await store.get("missing") is None


@pytest.mark.asyncio
async def test_delete(store):
    await store.set("k1", {"code": "a", "retry_count": 0})
    await store.delete("k1")
    assert await store.get("k1") is None


@pytest.mark.asyncio
async def test_verify_and_delete_success(store):
    await store.set("k1", {"code": "1234", "retry_count": 0})
    ok = await store.verify_and_delete("k1", "1234")
    assert ok is True
    assert await store.get("k1") is None


@pytest.mark.asyncio
async def test_verify_and_delete_wrong_code(store):
    await store.set("k1", {"code": "1234", "retry_count": 0})
    ok = await store.verify_and_delete("k1", "9999")
    assert ok is False
    assert await store.get("k1") == {"code": "1234", "retry_count": 0}


@pytest.mark.asyncio
async def test_verify_and_delete_missing_key(store):
    ok = await store.verify_and_delete("missing", "1234")
    assert ok is False


@pytest.mark.asyncio
async def test_incr_retry_count(store):
    await store.set("k1", {"code": "1234", "retry_count": 0})
    n = await store.incr_retry_count("k1")
    assert n == 1
    assert (await store.get("k1"))["retry_count"] == 1
    n = await store.incr_retry_count("k1")
    assert n == 2


@pytest.mark.asyncio
async def test_incr_retry_count_missing_returns_none(store):
    assert await store.incr_retry_count("missing") is None


@pytest.mark.asyncio
async def test_expiry(store):
    store = TTLCodeStore(maxsize=1000, default_ttl_seconds=60)
    await store.set("k1", {"code": "1234", "retry_count": 0}, ttl_seconds=0)
    # ttl_seconds=0 -> expiry in the past, get returns None
    val = await store.get("k1")
    assert val is None


@pytest.mark.asyncio
async def test_concurrent_atomic_verify_and_delete(store):
    await store.set("k1", {"code": "1234", "retry_count": 0})
    results = await asyncio.gather(
        store.verify_and_delete("k1", "1234"),
        store.verify_and_delete("k1", "1234"),
    )
    # exactly one should succeed
    assert sum(results) == 1
