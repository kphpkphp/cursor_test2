import os

CAPTCHA_TTL_SECONDS = int(os.environ.get("CAPTCHA_TTL_SECONDS", "300"))
SMS_TTL_SECONDS = int(os.environ.get("SMS_TTL_SECONDS", "600"))
SMS_SIGN_NAME = os.environ.get("SMS_SIGN_NAME", "慧之安信息技术")
SMS_TEMPLATE_CODE = os.environ.get("SMS_TEMPLATE_CODE", "SMS_501920457")
ALI_ACCESS_KEY_ID = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID", "")
ALI_ACCESS_KEY_SECRET = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET", "")



# 大陆手机号简单正则
PHONE_REGEX = r"^1[3-9]\d{9}$"
