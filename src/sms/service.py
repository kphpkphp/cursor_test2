import json
import random
import re
import string
from cache.store import TTLCodeStore
from user.repository import UserRepository


# 大陆手机号
PHONE_REGEX = re.compile(r"^1[3-9]\d{9}$")


class SMSService:
    def __init__(
        self,
        sms_cache: TTLCodeStore,
        captcha_cache: TTLCodeStore,
        ali_client,
        user_repo: UserRepository,
        sign_name: str,
        template_code: str,
        sms_ttl_seconds: int = 600,
    ):
        self._sms_cache = sms_cache
        self._captcha_cache = captcha_cache
        self._ali_client = ali_client
        self._user_repo = user_repo
        self._sign_name = sign_name
        self._template_code = template_code
        self._sms_ttl = sms_ttl_seconds

    async def send_sms(
        self,
        phone: str,
        username: str,
        captcha_key: str,
        captcha_value: str,
    ) -> None:
        if not PHONE_REGEX.match(phone):
            raise ValueError("invalid phone")
        if await self._user_repo.exists_by_username(username):
            raise ValueError("username already exists")
        ok = await self._captcha_cache.verify_and_delete(captcha_key, captcha_value)
        if not ok:
            raise ValueError("invalid or expired captcha")

        code = "".join(random.choices(string.digits, k=6))
        await self._sms_cache.set(
            phone,
            {"code": code, "retry_count": 0},
            ttl_seconds=self._sms_ttl,
        )

        from alibabacloud_dysmsapi20170525 import models as dysms_models
        from alibabacloud_tea_util import models as util_models

        req = dysms_models.SendSmsRequest(
            phone_numbers=phone,
            sign_name=self._sign_name,
            template_code=self._template_code,
            template_param=json.dumps({"code": code}),
        )
        runtime = util_models.RuntimeOptions()

        await self._ali_client.send_sms_with_options_async(req, runtime)
