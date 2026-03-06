import pytest
from httpx import ASGITransport, AsyncClient
from cache.store import TTLCodeStore
from captcha_svc.service import CaptchaService
from sms.service import SMSService
from user.repository import PseudoUserRepository
from app.main import create_app


@pytest.fixture
def captcha_cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=300)


@pytest.fixture
def sms_cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=600)


@pytest.fixture
def captcha_service(captcha_cache):
    return CaptchaService(captcha_cache, ttl_seconds=300)


@pytest.fixture
def sms_service(sms_cache, captcha_cache, captcha_service):
    from unittest.mock import AsyncMock, MagicMock
    mock_client = AsyncMock()
    mock_client.send_sms_with_options_async = AsyncMock(return_value=MagicMock(body=MagicMock(Code="OK")))
    return SMSService(
        sms_cache=sms_cache,
        captcha_cache=captcha_cache,
        ali_client=mock_client,
        user_repo=PseudoUserRepository(),
        sign_name="Test",
        template_code="SMS_123",
    )


@pytest.fixture
def app(captcha_cache, captcha_service, sms_cache, sms_service):
    return create_app(
        captcha_cache=captcha_cache,
        captcha_service=captcha_service,
        sms_service=sms_service,
    )


@pytest.mark.asyncio
async def test_post_sms_invalid_phone(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post(
            "/sms/send",
            json={"phone": "123", "username": "alice", "captcha_key": "k", "captcha_value": "1234"},
        )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_post_sms_invalid_captcha(app, captcha_cache):
    await captcha_cache.set("key1", {"code": "1234", "retry_count": 0})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post(
            "/sms/send",
            json={"phone": "13900001234", "username": "alice", "captcha_key": "key1", "captcha_value": "9999"},
        )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_post_sms_success(app, captcha_cache):
    await captcha_cache.set("key1", {"code": "1234", "retry_count": 0})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post(
            "/sms/send",
            json={"phone": "13900001234", "username": "alice", "captcha_key": "key1", "captcha_value": "1234"},
        )
    assert r.status_code == 200
