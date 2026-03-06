from typing import Optional
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from cache.store import TTLCodeStore
from captcha_svc.service import CaptchaService
from sms.client import create_sms_client
from sms.service import SMSService
from user.repository import PseudoUserRepository
from user.service import RegisterService
from app import config
from api import captcha as captcha_router
from api import sms as sms_router
from api import register as register_router


_captcha_cache: Optional[TTLCodeStore] = None
_captcha_service: Optional[CaptchaService] = None


def create_app(
    captcha_cache: Optional[TTLCodeStore] = None,
    captcha_service: Optional[CaptchaService] = None,
    sms_service=None,
    register_service=None,
) -> FastAPI:
    global _captcha_cache, _captcha_service
    _captcha_cache = captcha_cache or TTLCodeStore(
        maxsize=1000, default_ttl_seconds=config.CAPTCHA_TTL_SECONDS
    )
    _captcha_service = captcha_service or CaptchaService(
        _captcha_cache, ttl_seconds=config.CAPTCHA_TTL_SECONDS
    )

    app = FastAPI(title="SMS Register API")

    frontend_dir = Path(__file__).resolve().parents[1] / "frontend"
    static_dir = frontend_dir / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    index_path = frontend_dir / "index.html"

    @app.get("/")
    async def index():
        if index_path.exists():
            return FileResponse(str(index_path), media_type="text/html")
        return {"ok": True, "message": "frontend not found"}

    app.state.captcha_service = _captcha_service
    if sms_service is not None:
        app.state.sms_service = sms_service
        app.include_router(sms_router.router, tags=["sms"])
    if register_service is not None:
        app.state.register_service = register_service
        app.include_router(register_router.router, tags=["register"])

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    app.include_router(captcha_router.router, tags=["captcha"])

    return app


def get_captcha_service() -> CaptchaService:
    if _captcha_service is None:
        raise RuntimeError("CaptchaService not initialized")
    return _captcha_service


def create_production_app() -> FastAPI:
    """装配所有依赖，用于 uvicorn 启动。"""
    captcha_cache = TTLCodeStore(
        maxsize=1000, default_ttl_seconds=config.CAPTCHA_TTL_SECONDS
    )
    sms_cache = TTLCodeStore(
        maxsize=1000, default_ttl_seconds=config.SMS_TTL_SECONDS
    )
    captcha_service = CaptchaService(
        captcha_cache, ttl_seconds=config.CAPTCHA_TTL_SECONDS
    )
    user_repo = PseudoUserRepository()  # TODO: 替换为真实 DB
    ali_client = create_sms_client(
        config.ALI_ACCESS_KEY_ID or None,
        config.ALI_ACCESS_KEY_SECRET or None,
    )
    sms_service = SMSService(
        sms_cache=sms_cache,
        captcha_cache=captcha_cache,
        ali_client=ali_client,
        user_repo=user_repo,
        sign_name=config.SMS_SIGN_NAME,
        template_code=config.SMS_TEMPLATE_CODE,
        sms_ttl_seconds=config.SMS_TTL_SECONDS,
    )
    register_service = RegisterService(sms_cache=sms_cache, user_repo=user_repo)
    return create_app(
        captcha_cache=captcha_cache,
        captcha_service=captcha_service,
        sms_service=sms_service,
        register_service=register_service,
    )


app = create_production_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
