import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from cache.store import TTLCodeStore
from captcha_svc.service import CaptchaService


@pytest.fixture
def cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=300)


@pytest.fixture
def service(cache):
    return CaptchaService(cache, ttl_seconds=300)


@pytest.mark.asyncio
async def test_generate_returns_key_and_image_bytes(service, cache):
    key, image_bytes = await service.generate()
    assert isinstance(key, str)
    assert len(key) > 0
    assert isinstance(image_bytes, bytes)
    assert len(image_bytes) > 0


@pytest.mark.asyncio
async def test_generate_stores_code_in_cache(service, cache):
    key, _ = await service.generate()
    val = await cache.get(key)
    assert val is not None
    assert "code" in val
    assert "retry_count" in val
    assert len(val["code"]) == 4
    assert val["retry_count"] == 0


@pytest.mark.asyncio
async def test_generate_code_is_numeric(service):
    key, _ = await service.generate()
    val = await service._cache.get(key)
    assert val["code"].isdigit()
