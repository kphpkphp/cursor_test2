from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from sms.service import SMSService

router = APIRouter()


class SendSmsBody(BaseModel):
    phone: str
    username: str
    captcha_key: str
    captcha_value: str


def get_sms_service(request: Request) -> SMSService:
    return request.app.state.sms_service


@router.post("/sms/send")
async def send_sms(
    body: SendSmsBody,
    service: SMSService = Depends(get_sms_service),
):
    try:
        await service.send_sms(
            phone=body.phone,
            username=body.username,
            captcha_key=body.captcha_key,
            captcha_value=body.captcha_value,
        )
        
        
        return {"ok": True}
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(e))
