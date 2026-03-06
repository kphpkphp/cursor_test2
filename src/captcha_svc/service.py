import asyncio
import random
import string
import uuid
from captcha.image import ImageCaptcha
from cache.store import TTLCodeStore


class CaptchaService:
    def __init__(self, cache: TTLCodeStore, ttl_seconds: int = 300):
        self._cache = cache
        self._ttl = ttl_seconds
        self._image = ImageCaptcha()

    async def generate(self) -> tuple[str, bytes]:
        code = "".join(random.choices(string.digits, k=4))
        image_bytes = await asyncio.to_thread(self._generate_image, code)
        key = str(uuid.uuid4())
        await self._cache.set(
            key,
            {"code": code, "retry_count": 0},
            ttl_seconds=self._ttl,
        )
        return key, image_bytes

    def _generate_image(self, code: str) -> bytes:
        data = self._image.generate(code)
        if hasattr(data, "read"):
            return data.read()
        return data
