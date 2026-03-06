# 接口文档（供前端调用）

## 基础信息

- Base URL：同域（前端挂在同一个 FastAPI 服务上）
- Content-Type：JSON 请求请使用 `application/json`

## 1) 获取图形验证码

- **URL**：`GET /captcha`
- **请求参数**：无
- **成功响应**
  - **状态码**：200
  - **响应体**：PNG 图片二进制（`image/png`）
  - **响应头**：`X-Captcha-Key`（验证码 key）

前端调用要点：

- 用 `fetch("/captcha")` 获取响应
- 从响应头读取 `X-Captcha-Key` 作为 `captcha_key`
- 读取响应 body 为 `blob()` 并显示为图片

## 2) 发送短信验证码

- **URL**：`POST /sms/send`
- **请求体（JSON）**

```json
{
  "phone": "13900001234",
  "username": "alice",
  "captcha_key": "xxxx",
  "captcha_value": "1234"
}
```

- **成功响应**

```json
{ "ok": true }
```

- **失败响应**
  - **状态码**：400
  - **响应体**

```json
{ "detail": "invalid phone | username already exists | invalid or expired captcha" }
```

## 3) 注册

- **URL**：`POST /register`
- **请求体（JSON）**

```json
{
  "phone": "13900001234",
  "username": "alice",
  "password": "secret",
  "sms_code": "123456"
}
```

- **成功响应**

```json
{ "ok": true }
```

- **失败响应**
  - **状态码**：400
  - **响应体**

```json
{ "detail": "invalid phone | invalid sms code | username already exists" }
```

