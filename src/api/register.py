from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from user.service import RegisterService

router = APIRouter()


class RegisterBody(BaseModel):
    phone: str
    username: str
    password: str
    sms_code: str


def get_register_service(request: Request) -> RegisterService:
    return request.app.state.register_service


@router.post("/register")
async def register(
    body: RegisterBody,
    service: RegisterService = Depends(get_register_service),
):
    try:
        await service.register(
            phone=body.phone,
            username=body.username,
            password=body.password,
            sms_code=body.sms_code,
        )
        return {"ok": True}
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(e))
