import re
from passlib.context import CryptContext
from cache.store import TTLCodeStore
from user.repository import UserRepository

PHONE_REGEX = re.compile(r"^1[3-9]\d{9}$")
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


class RegisterService:
    def __init__(self, sms_cache: TTLCodeStore, user_repo: UserRepository):
        self._sms_cache = sms_cache
        self._user_repo = user_repo

    async def register(
        self,
        phone: str,
        username: str,
        password: str,
        sms_code: str,
    ) -> None:
        if not PHONE_REGEX.match(phone):
            raise ValueError("invalid phone")
        ok = await self._sms_cache.verify_and_delete(phone, sms_code)
        if not ok:
            raise ValueError("invalid or expired sms code")
        if await self._user_repo.exists_by_username(username):
            raise ValueError("username already exists")
        password_hash = pwd_ctx.hash(password)
        await self._user_repo.create(phone=phone, username=username, password_hash=password_hash)
