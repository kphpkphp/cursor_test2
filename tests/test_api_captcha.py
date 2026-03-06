import pytest
from httpx import ASGITransport, AsyncClient
from cache.store import TTLCodeStore
from captcha_svc.service import CaptchaService
from app.main import create_app


@pytest.fixture
def cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=300)


@pytest.fixture
def captcha_service(cache):
    return CaptchaService(cache, ttl_seconds=300)


@pytest.fixture
def app(cache, captcha_service):
    return create_app(captcha_cache=cache, captcha_service=captcha_service)


@pytest.mark.asyncio
async def test_get_captcha_returns_200_and_image(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        r = await client.get("/captcha")
    assert r.status_code == 200
    assert r.headers.get("content-type", "").startswith("image/png")
    assert "x-captcha-key" in [h.lower() for h in r.headers] or "captcha_key" in r.headers
    assert len(r.content) > 0
