---
name: Python 异步短信注册 TDD
overview: 基于 FastAPI 的异步短信注册系统：TTLCache 原子缓存、captcha 库生成图形验证码、阿里云短信 SDK 发送验证码、注册接口消费短信码并写库。严格 TDD，先写测试再实现；数据库层用接口+伪代码，由你后续补全。
todos: []
isProject: false
---

# Python 异步短信注册功能实现计划

## 技术选型


| 组件     | 选型                                 | 说明                                          |
| ------ | ---------------------------------- | ------------------------------------------- |
| Web 框架 | FastAPI                            | 原生 async、自动 OpenAPI                         |
| 缓存     | cachetools.TTLCache + asyncio.Lock | 内存 TTL，Lock 保证原子性                           |
| 图形验证码  | captcha (ImageCaptcha)             | `pip install captcha`，生成在 `to_thread` 中避免阻塞 |
| 短信     | alibabacloud_dysmsapi20170525      | 使用 `send_sms_with_options_async`            |
| 测试     | pytest + pytest-asyncio + httpx    | 异步接口测试                                      |


## 项目结构（建议）

```
src/
  app/
    main.py              # FastAPI 入口、路由挂载
    config.py            # 配置（TTL、短信模板等）
  cache/
    store.py             # TTLCache 封装（原子 GET/SET/DELETE/verify_and_delete/incr_retry_count）
  captcha/
    service.py           # 生成验证码图片 + 存 cache，返回 image/key
  sms/
    client.py            # 阿里 SDK 封装（async）
    service.py           # 校验手机号、用户名、消费图形验证码、发短信
  user/
    repository.py        # 用户仓储接口 + 伪实现（查重、写入）
    service.py           # 注册逻辑：消费短信码 + 调 repository
  api/
    captcha.py           # GET 图形验证码
    sms.py               # POST 发送短信
    register.py          # POST 注册
tests/
  test_cache_store.py
  test_captcha_service.py
  test_sms_service.py
  test_register_service.py
  test_api_*.py          # 可选：端到端 API 测试
requirements.txt
```

## 1. 缓存层（TTLCache + 原子接口）

- **存储结构**：一个 key 对应一个 value，建议 `{ "code": str, "retry_count": int }`，captcha 与短信可复用同一结构或拆两个 cache（如 `captcha_cache` / `sms_cache`）。
- **原子性**：所有读写通过 `asyncio.Lock` 包裹，在 lock 内完成 GET/SET/DELETE/verify_and_delete/incr_retry_count，保证单进程内原子。
- **接口**：
  - `get(key) -> value | None`
  - `set(key, value, ttl_seconds)`
  - `delete(key)`
  - `verify_and_delete(key, expected_code) -> bool`：在 lock 内 get、比较、delete 后返回是否匹配
  - `incr_retry_count(key) -> int | None`：在 lock 内 get、retry_count+1、set 回，返回新值或 None

**TDD 顺序**：先写 `tests/test_cache_store.py`（用例：set/get、过期、verify_and_delete 成功与失败、incr_retry_count、并发下原子性），再实现 `cache/store.py`。

## 2. 图形验证码 GET 接口

- **流程**：请求 GET → 生成随机码（如 4 位数字）→ 用 `captcha.image.ImageCaptcha` 生成图片（同步调用用 `asyncio.to_thread`）→ 将 `{code, retry_count}` 写入上述 cache（key 可为 UUID），设置 TTL（如 5 分钟）→ 响应返回图片（PNG） + `X-Captcha-Key`（或 JSON body 中 `captcha_key`）供前端提交短信接口时带上。
- **TDD**：先写 `tests/test_captcha_service.py`（生成返回 key 与图片 bytes、同一 key 能从 cache 取到 code），再写 `captcha/service.py`；再写 `tests/test_api_captcha.py`（GET 返回 200、Content-Type image/png、header 含 captcha_key），最后在 `api/captcha.py` 中实现 GET。

## 3. 发送短信 POST 接口（阿里 SDK）

- **请求体**：如 `{ "phone": "...", "username": "...", "captcha_key": "...", "captcha_value": "..." }`。
- **校验顺序**：
  1. 手机号格式（如大陆 11 位正则）。
  2. 用户名是否已存在：调用 `user.repository.exists_by_username(username)`（接口你先写伪代码，返回 False 表示不存在）。
  3. 消费图形验证码：调用 `cache.store.verify_and_delete(captcha_key, captcha_value)`，失败则 400。
  4. （可选）同一手机/用户限流：可用 cache 记录发送时间或次数，防止刷接口。
- **发短信**：生成 6 位短信验证码，写入 sms_cache（key 建议用 phone 或 phone+username），TTL 如 10 分钟；调用阿里 `client.send_sms_with_options_async(SendSmsRequest(phone_numbers=..., sign_name=..., template_code=..., template_param=json.dumps({"code": sms_code})), runtime)`；凭证从环境变量 `ALIBABA_CLOUD_ACCESS_KEY_ID` / `ALIBABA_CLOUD_ACCESS_KEY_SECRET` 读取（与官方文档一致）。
- **TDD**：先写 `tests/test_sms_service.py`（mock 阿里 client 与 repository：手机非法/用户名已存在/验证码错误时抛业务错误或返回明确结果；成功时 cache 有短信码、阿里 send 被调用一次），再实现 `sms/service.py` 与 `sms/client.py`；最后写 `tests/test_api_sms.py`（POST 各种校验失败与成功），实现 `api/sms.py`。

## 4. 注册接口 POST

- **请求体**：如 `{ "phone": "...", "username": "...", "password": "...", "sms_code": "..." }`。
- **逻辑**：校验手机号格式 → 调用 `cache.store.verify_and_delete(phone, sms_code)` 消费短信验证码（key 设计需与发送时一致，如用 phone）→ 再次检查用户名是否存在 → 密码做简单哈希（如 passlib bcrypt）→ 调用 `user.repository.create(...)` 写入（伪代码，你后续补 DB）。
- **TDD**：先写 `tests/test_register_service.py`（短信码错误/已用过、用户名重复、成功时 verify_and_delete 与 create 各被调用一次），再写 `user/service.py` 与 `user/repository.py`（接口 + 伪实现）；再写 `tests/test_api_register.py`，实现 `api/register.py`。

## 5. 数据库与配置（伪代码约定）

- **用户仓储接口**（如 `user/repository.py`）：
  - `exists_by_username(username: str) -> bool`
  - `create(phone: str, username: str, password_hash: str) -> None`（或返回 id）
- 实现类里可先 `return False` / `pass` 或写注释“TODO: 接入 DB”，便于你后续替换为真实 DB。
- 配置项集中到 `config.py`：cache TTL（captcha/sms）、短信 sign_name、template_code、endpoint 等，可从环境变量读取。

## 6. 依赖与运行

- **requirements.txt** 建议包含：`fastapi`, `uvicorn[standard]`, `cachetools`, `captcha`, `alibabacloud_dysmsapi20170525`, `alibabacloud_tea_openapi`, `pytest`, `pytest-asyncio`, `httpx`, `passlib[bcrypt]`。
- 阿里 SDK 异步示例见官方文档，使用 `send_sms_with_options_async` 即可在 async 路径中不阻塞。

## 接口汇总


| 方法   | 路径        | 说明                          |
| ---- | --------- | --------------------------- |
| GET  | /captcha  | 返回验证码图片 + captcha_key       |
| POST | /sms/send | 手机号+用户名+图形验证码，发短信           |
| POST | /register | 手机号+用户名+密码+短信码，注册（消费短信码并写库） |


## 实现顺序（TDD）

1. **Cache**：测试 → `cache/store.py`（TTLCache + asyncio.Lock）。
2. **Captcha**：测试 → `captcha/service.py` → API 测试 → `api/captcha.py`。
3. **SMS**：测试 → `sms/client.py` + `sms/service.py` → API 测试 → `api/sms.py`。
4. **User**：测试 → `user/repository.py`（接口+伪代码）→ `user/service.py`。
5. **Register**：测试 → `api/register.py`。
6. 在 `main.py` 挂载路由、注入 cache/config，并写 `config.py`。

按上述顺序可在每个环节先红后绿，数据库部分保持接口与伪实现，便于你后续替换为真实持久化。