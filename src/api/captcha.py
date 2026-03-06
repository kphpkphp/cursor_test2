from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response

from captcha_svc.service import CaptchaService

router = APIRouter()


def get_captcha_service(request: Request) -> CaptchaService:
    return request.app.state.captcha_service


@router.get("/captcha")
async def get_captcha(service: CaptchaService = Depends(get_captcha_service)):
    key, image_bytes = await service.generate()
    return Response(
        content=image_bytes,
        media_type="image/png",
        headers={"X-Captcha-Key": key},
    )
