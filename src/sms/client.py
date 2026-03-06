import os
from alibabacloud_dysmsapi20170525.client import Client as DysmsClient
from alibabacloud_tea_openapi import models as open_api_models


def create_sms_client(
    access_key_id: str | None = None,
    access_key_secret: str | None = None,
) -> DysmsClient:
    config = open_api_models.Config(
        access_key_id=access_key_id or os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID", ""),
        access_key_secret=access_key_secret or os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET", ""),
    )
    config.endpoint = "dysmsapi.aliyuncs.com"
    return DysmsClient(config)
