import pytest
from unittest.mock import AsyncMock, MagicMock
from cache.store import TTLCodeStore
from sms.service import SMSService


@pytest.fixture
def sms_cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=600)


@pytest.fixture
def captcha_cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=300)


@pytest.fixture
def mock_ali_client():
    return AsyncMock()


@pytest.fixture
def mock_user_repo():
    repo = MagicMock()
    repo.exists_by_username = AsyncMock(return_value=False)
    return repo


@pytest.fixture
def sms_service(sms_cache, captcha_cache, mock_ali_client, mock_user_repo):
    return SMSService(
        sms_cache=sms_cache,
        captcha_cache=captcha_cache,
        ali_client=mock_ali_client,
        user_repo=mock_user_repo,
        sign_name="TestSign",
        template_code="SMS_123",
    )


@pytest.mark.asyncio
async def test_send_sms_invalid_phone(sms_service):
    with pytest.raises(ValueError):
        await sms_service.send_sms(
            phone="123",
            username="alice",
            captcha_key="key1",
            captcha_value="1234",
        )


@pytest.mark.asyncio
async def test_send_sms_username_exists(sms_service, mock_user_repo):
    mock_user_repo.exists_by_username.return_value = True
    with pytest.raises(ValueError):
        await sms_service.send_sms(
            phone="13900001234",
            username="alice",
            captcha_key="key1",
            captcha_value="1234",
        )


@pytest.mark.asyncio
async def test_send_sms_captcha_wrong(sms_service, captcha_cache):
    await captcha_cache.set("key1", {"code": "1234", "retry_count": 0})
    with pytest.raises(ValueError):
        await sms_service.send_sms(
            phone="13900001234",
            username="alice",
            captcha_key="key1",
            captcha_value="9999",
        )


@pytest.mark.asyncio
async def test_send_sms_success_stores_code_and_calls_ali(
    sms_service, sms_cache, captcha_cache, mock_ali_client
):
    await captcha_cache.set("key1", {"code": "1234", "retry_count": 0})
    mock_ali_client.send_sms_with_options_async = AsyncMock(return_value=MagicMock(body=MagicMock(Code="OK")))

    await sms_service.send_sms(
        phone="13900001234",
        username="alice",
        captcha_key="key1",
        captcha_value="1234",
    )

    val = await sms_cache.get("13900001234")
    assert val is not None
    assert "code" in val
    assert len(val["code"]) == 6
    assert mock_ali_client.send_sms_with_options_async.called
