import pytest
from unittest.mock import AsyncMock, MagicMock
from cache.store import TTLCodeStore
from user.repository import UserRepository
from user.service import RegisterService


@pytest.fixture
def sms_cache():
    return TTLCodeStore(maxsize=100, default_ttl_seconds=600)


@pytest.fixture
def mock_user_repo():
    repo = MagicMock(spec=UserRepository)
    repo.exists_by_username = AsyncMock(return_value=False)
    repo.create = AsyncMock(return_value=None)
    return repo


@pytest.fixture
def register_service(sms_cache, mock_user_repo):
    return RegisterService(sms_cache=sms_cache, user_repo=mock_user_repo)


@pytest.mark.asyncio
async def test_register_invalid_phone(register_service):
    with pytest.raises(ValueError):
        await register_service.register(
            phone="123",
            username="alice",
            password="secret",
            sms_code="123456",
        )


@pytest.mark.asyncio
async def test_register_wrong_sms_code(register_service, sms_cache):
    await sms_cache.set("13900001234", {"code": "123456", "retry_count": 0})
    with pytest.raises(ValueError):
        await register_service.register(
            phone="13900001234",
            username="alice",
            password="secret",
            sms_code="999999",
        )


@pytest.mark.asyncio
async def test_register_username_exists(register_service, sms_cache, mock_user_repo):
    await sms_cache.set("13900001234", {"code": "123456", "retry_count": 0})
    mock_user_repo.exists_by_username.return_value = True
    with pytest.raises(ValueError):
        await register_service.register(
            phone="13900001234",
            username="alice",
            password="secret",
            sms_code="123456",
        )


@pytest.mark.asyncio
async def test_register_success_consumes_sms_and_creates(
    register_service, sms_cache, mock_user_repo
):
    await sms_cache.set("13900001234", {"code": "123456", "retry_count": 0})
    await register_service.register(
        phone="13900001234",
        username="alice",
        password="secret",
        sms_code="123456",
    )
    assert await sms_cache.get("13900001234") is None
    mock_user_repo.create.assert_called_once()
    call = mock_user_repo.create.call_args
    assert call.kwargs["phone"] == "13900001234"
    assert call.kwargs["username"] == "alice"
    assert call.kwargs["password_hash"] != "secret"  # hashed
