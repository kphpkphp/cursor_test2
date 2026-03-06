import pytest
from httpx import ASGITransport, AsyncClient
from cache.store import TTLCodeStore
from captcha_svc.service import CaptchaService
from user.repository import PseudoUserRepository
from user.service import RegisterService
from app.main import create_app


@pytest.fixture
def captcha_cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=300)


@pytest.fixture
def captcha_service(captcha_cache):
    return CaptchaService(captcha_cache, ttl_seconds=300)


@pytest.fixture
def sms_cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=600)


@pytest.fixture
def register_service(sms_cache):
    return RegisterService(sms_cache=sms_cache, user_repo=PseudoUserRepository())


@pytest.fixture
def app(captcha_cache, captcha_service, register_service):
    return create_app(
        captcha_cache=captcha_cache,
        captcha_service=captcha_service,
        register_service=register_service,
    )


@pytest.mark.asyncio
async def test_register_invalid_phone(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post(
            "/register",
            json={"phone": "123", "username": "alice", "password": "secret", "sms_code": "123456"},
        )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_register_invalid_sms_code(app, sms_cache):
    # register_service uses its own sms_cache; we need to set on that. The fixture register_service has sms_cache injected.
    # So we need to pre-populate the same sms_cache that register_service uses.
    # In fixture: register_service(sms_cache) -> service with that cache. app(app) gets register_service from fixture which has sms_cache. So when we build app we have register_service with some sms_cache. We need to set that cache. So in test we need access to sms_cache - we have it in fixture. And register_service(sms_cache) so they share. So await sms_cache.set(...) will populate the cache that register_service uses.
    await sms_cache.set("13900001234", {"code": "123456", "retry_count": 0})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post(
            "/register",
            json={"phone": "13900001234", "username": "alice", "password": "secret", "sms_code": "999999"},
        )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_register_success(app, sms_cache):
    await sms_cache.set("13900001234", {"code": "123456", "retry_count": 0})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post(
            "/register",
            json={"phone": "13900001234", "username": "alice", "password": "secret", "sms_code": "123456"},
        )
    assert r.status_code == 200
    assert await sms_cache.get("13900001234") is None
