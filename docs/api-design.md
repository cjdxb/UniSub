# UniSub 接口设计文档

## 1. 接口约定

### 1.1 基础路径

Web 管理接口统一使用：

```text
/api
```

客户端订阅拉取接口：

```text
/sub/{token}
```

### 1.2 鉴权方式

| 接口类型 | 鉴权 |
| --- | --- |
| 登录、初始化状态、健康检查 | 无需登录 |
| `/api/**` 管理接口 | 需要登录 Cookie |
| `/api/admin/**` | 需要登录且用户角色为 `admin` |
| `/sub/{token}` | 不需要登录 Cookie，仅校验订阅 token |

登录成功后后端写入 HttpOnly Cookie：

- `HttpOnly=true`
- `SameSite=Lax`
- 生产环境 `Secure=true`
- 有过期时间

### 1.3 JSON 响应格式

成功响应：

```json
{
  "success": true,
  "data": {}
}
```

失败响应：

```json
{
  "success": false,
  "error": {
    "code": "FETCH_TIMEOUT",
    "messageKey": "errors.fetchTimeout",
    "messageParams": {},
    "details": {}
  }
}
```

说明：

- API 不返回固定语言的用户展示文案。
- `messageKey` 和 `messageParams` 由前端按当前语言渲染。
- `details` 可包含字段错误、引用数量、受影响订阅名等安全信息。
- `details` 不得包含完整原始订阅 URL、完整 token、URL 密文或敏感 query。

### 1.4 分页格式

列表接口默认支持分页。

请求参数：

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| page | number | 1 | 页码 |
| pageSize | number | 20 | 每页数量，最大 100 |

响应：

```json
{
  "success": true,
  "data": {
    "items": [],
    "page": 1,
    "pageSize": 20,
    "total": 0
  }
}
```

### 1.5 通用错误码

| 错误码 | HTTP | 说明 |
| --- | --- | --- |
| `UNAUTHORIZED` | 401 | 未登录 |
| `FORBIDDEN` | 403 | 无权访问 |
| `NOT_FOUND` | 404 | 资源不存在或无权访问 |
| `VALIDATION_FAILED` | 422 | 请求参数错误（Pydantic 校验失败） |
| `CONFIG_VALIDATION_FAILED` | 400 | 规则或模板校验失败 |
| `SERVER_ERROR` | 500 | 服务端错误 |

订阅转换相关错误码沿用需求文档，包括：

```text
TOKEN_INVALID
TOKEN_EXPIRED
INVALID_URL
BLOCKED_PRIVATE_HOST
FETCH_TIMEOUT
FETCH_FAILED
FETCH_TOO_LARGE
INVALID_BASE64
UNSUPPORTED_SUBSCRIPTION_FORMAT
EMPTY_SUBSCRIPTION
NO_SOURCE_SUBSCRIPTION_SELECTED
SOURCE_SUBSCRIPTION_NOT_FOUND
NODE_NAME_CONFLICT_UNRESOLVED
UNSUPPORTED_PROTOCOL
PARTIAL_PARSE_FAILED
YAML_GENERATE_FAILED
```

说明：当前实现中 `messageKey` 的命名风格尚不统一——部分接口（如规则、模板校验）使用固定 camelCase key（如 `errors.configValidationFailed`），部分接口（如原始订阅拉取、订阅转换相关错误）使用 `f"errors.{code.lower()}"` 动态拼接，产出 snake_case key（如 `errors.fetch_timeout`），个别分支甚至直接把后端异常原文透出为 `messageKey`。前端渲染时需要兼容这几种命名风格，后续如统一收敛，应在此更新。

### 1.6 敏感信息返回原则

| 信息 | 常规接口 | 特殊接口 |
| --- | --- | --- |
| 原始订阅 URL | 不返回完整值 | 创建 / 更新时也不回显完整值 |
| token | 只返回脱敏值 | 创建、重置、复制链接接口可返回完整订阅链接 |
| token hash | 不返回 | 不返回 |
| token 明文 | 不直接作为字段返回 | 仅通过完整订阅链接返回 |
| URL 密文 | 不返回 | 不返回 |

## 2. 多语言接口

## 2.1 获取多语言配置

```http
GET /api/i18n/config
```

鉴权：

- 无需登录。

成功：

```json
{
  "success": true,
  "data": {
    "siteName": "UniSub",
    "siteSubtitle": "订阅转换工具",
    "defaultLocale": "zh-CN",
    "supportedLocales": ["zh-CN"]
  }
}
```

说明：

- 登录页也需要调用该接口。
- `siteName` / `siteSubtitle` 由管理员在系统设置中维护，用于登录页、侧边栏和浏览器标题等品牌展示。
- `supportedLocales` 为语言代码字符串数组，前端目前内置 `zh-CN` / `en` 两套文案，语言名称由前端本地渲染，不依赖后端下发的翻译 key。
- 前端语言选择优先级：用户设置、本地语言选择、浏览器 `Accept-Language`、系统默认语言（详见交互设计文档中关于前端当前实现的说明）。

## 3. 认证接口

## 3.1 登录

```http
POST /api/auth/login
```

请求：

```json
{
  "username": "admin",
  "password": "your-password"
}
```

成功：

```json
{
  "success": true,
  "data": {
    "user": {
      "id": "usr_xxx",
      "username": "admin",
      "role": "admin"
    }
  }
}
```

失败：

```json
{
  "success": false,
  "error": {
    "code": "INVALID_CREDENTIALS",
    "messageKey": "errors.invalidCredentials",
    "messageParams": {},
    "details": {}
  }
}
```

说明：

- 失败时不区分用户名不存在或密码错误。
- 连续失败限制需要后端实现，前端禁用只是体验层；当前版本后端和前端均未实现连续失败限制。
- `user` 对象当前不含 `locale` 字段（`users` 表没有该列），用户界面语言保存在 `user_settings.locale`，需要单独调用 `GET /api/user/settings` 获取。

## 3.2 退出登录

```http
POST /api/auth/logout
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

## 3.3 当前用户

```http
GET /api/auth/me
```

成功：

```json
{
  "success": true,
  "data": {
    "user": {
      "id": "usr_xxx",
      "username": "admin",
      "role": "admin"
    }
  }
}
```

未登录返回 `UNAUTHORIZED`。

## 4. 初始化接口

系统初始化由管理员在部署时通过命令行完成，不提供初始化提交接口。本节仅保留只读的状态查询接口，供前端检测系统是否已完成初始化。初始化命令详见技术设计文档「初始化流程」一节。

## 4.1 初始化状态

```http
GET /api/setup/status
```

成功：

```json
{
  "success": true,
  "data": {
    "initialized": false
  }
}
```

说明：

- 无需登录即可调用。
- `initialized` 为 `false` 时，前端跳转登录页并提示需由管理员通过命令行初始化；不渲染任何初始化表单。

## 5. 原始订阅接口

以下接口均需要登录。

## 5.1 获取原始订阅列表

```http
GET /api/source-subscriptions
```

成功：

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "src_xxx",
        "name": "订阅名A",
        "urlDisplay": "example.com/****",
        "userAgent": null,
        "enabled": true,
        "lastFetchAt": null,
        "lastErrorCode": null,
        "lastErrorKey": null,
        "createdAt": "2026-06-02T00:00:00Z",
        "updatedAt": "2026-06-02T00:00:00Z"
      }
    ],
    "page": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

说明：

- 不返回完整原始订阅 URL。
- `userAgent` 可截断返回，避免页面撑开。

## 5.2 创建原始订阅

```http
POST /api/source-subscriptions
```

请求：

```json
{
  "name": "订阅名A",
  "url": "https://example.com/api/v1/client/subscribe?token=xxx",
  "userAgent": null,
  "nodeCacheTtlSeconds": 86400
}
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "src_xxx",
    "name": "订阅名A",
    "urlDisplay": "example.com/****",
    "userAgent": null,
    "enabled": true
  }
}
```

校验：

- `name` 必填，1-64 字符。
- `url` 必填，仅允许 `http` / `https`。
- 后端必须执行 SSRF 基础校验，完整拉取前仍需再次校验。

说明：当前实现未对同用户下 `name` 做唯一性校验，允许重名。

## 5.3 获取原始订阅详情

```http
GET /api/source-subscriptions/{id}
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "src_xxx",
    "name": "订阅名A",
    "urlDisplay": "example.com/****",
    "userAgent": null,
    "enabled": true,
    "lastFetchAt": "2026-06-02T00:00:00Z",
    "lastErrorCode": null,
    "lastErrorKey": null
  }
}
```

说明：

- 编辑时不回显完整 URL。
- 当前实现响应中不包含 `lastErrorParams` 字段（模型已预留该列，但序列化时尚未输出）。

## 5.4 更新原始订阅

```http
PUT /api/source-subscriptions/{id}
```

请求：

```json
{
  "name": "订阅名A",
  "url": "https://example.com/new-subscribe?token=xxx",
  "userAgent": "Clash Verge/1.0",
  "nodeCacheTtlSeconds": 86400
}
```

说明：

- `url` 可选。
- 若不传 `url`，表示不修改原 URL。
- 若传入空字符串，按参数错误处理。

成功响应同详情。

## 5.5 删除原始订阅

```http
DELETE /api/source-subscriptions/{id}
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

说明：

- 若该订阅被输出订阅引用，后端可返回受影响输出订阅信息，也可允许删除后让后续刷新失败。
- 第一版建议返回受影响信息给前端提示。

## 5.6 强制刷新节点

```http
POST /api/source-subscriptions/{id}/refresh
```

成功：

```json
{
  "success": true,
  "data": {
    "nodeCount": 20,
    "types": ["ss", "vless"],
    "sampleNodeNames": ["香港 01", "日本 02"]
  }
}
```

失败示例：

```json
{
  "success": false,
  "error": {
    "code": "FETCH_TIMEOUT",
    "messageKey": "errors.fetchTimeout",
    "messageParams": {},
    "details": {}
  }
}
```

## 6. 输出订阅接口

以下接口均需要登录。

## 6.1 创建输出订阅

```http
POST /api/conversions
```

请求：

```json
{
  "name": "我的合并订阅",
  "sourceIds": ["src_123", "src_456"],
  "ruleId": "rule_123",
  "autoRenameNodes": true,
  "outputFormat": "sing_box"
}
```

成功：

```json
{
  "success": true,
  "data": {
    "conversionId": "conv_123",
    "subscriptionUrl": "https://example.com/sub/sub_token_xxx",
    "subscriptionUrlMasked": "https://example.com/sub/****abcd",
    "nodeCount": 20,
    "sampleNodeNames": ["订阅名A-香港 01", "订阅名B-日本 02"],
    "tokenExpiresAt": "2026-08-31T00:00:00Z",
    "outputFormat": "sing_box"
  }
}
```

说明：

- 创建成功时允许返回完整订阅链接。
- 后端必须校验 source 和 rule 是否属于当前用户或为系统规则。
- `outputFormat` 必填，可选 `clash`、`clash_meta`、`sing_box`。
- 当前版本部分原始订阅失败时整体创建失败。

## 6.2 获取输出订阅列表

```http
GET /api/conversions
```

成功：

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "conv_123",
        "name": "我的合并订阅",
        "sourceSubscriptions": [
          {
            "id": "src_123",
            "name": "订阅名A"
          }
        ],
        "ruleId": "rule_123",
        "ruleName": "默认规则",
        "autoRenameNodes": true,
        "outputFormat": "sing_box",
        "nodeCount": 20,
        "tokenDisplay": "****abcd",
        "subscriptionUrlMasked": "https://example.com/sub/****abcd",
        "tokenExpiresAt": "2026-08-31T00:00:00Z",
        "lastSuccessAt": "2026-06-02T00:00:00Z",
        "lastRefreshAt": "2026-06-02T00:00:00Z",
        "lastErrorCode": null,
        "lastErrorKey": null,
        "status": "active"
      }
    ],
    "page": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

说明：

- 列表不返回完整订阅链接。
- 当前实现响应中不含 `tokenStatus`、`lastErrorParams` 字段；前端根据 `tokenExpiresAt` 自行计算 token 状态（有效 / 即将过期 / 已过期）。

## 6.3 获取输出订阅详情

```http
GET /api/conversions/{id}
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "conv_123",
    "name": "我的合并订阅",
    "sourceSubscriptions": [
      {
        "id": "src_123",
        "name": "订阅名A",
        "lastErrorCode": null,
        "lastErrorKey": null
      }
    ],
    "ruleId": "rule_123",
    "ruleName": "默认规则",
    "autoRenameNodes": true,
    "outputFormat": "sing_box",
    "nodeCount": 20,
    "sampleNodeNames": ["订阅名A-香港 01"],
    "tokenDisplay": "****abcd",
    "subscriptionUrlMasked": "https://example.com/sub/****abcd",
    "tokenExpiresAt": "2026-08-31T00:00:00Z",
    "lastSuccessAt": "2026-06-02T00:00:00Z",
    "lastRefreshAt": "2026-06-02T00:00:00Z",
    "lastErrorCode": null,
    "lastErrorKey": null,
    "status": "active"
  }
}
```

说明：

- 详情页常规加载不返回完整订阅链接。
- 复制完整链接使用单独接口。
- 当前实现响应中不含 `tokenStatus`、`lastErrorParams` 字段；前端根据 `tokenExpiresAt` 自行计算 token 状态。

## 6.4 获取完整订阅链接

```http
GET /api/conversions/{id}/subscription-link
```

成功：

```json
{
  "success": true,
  "data": {
    "subscriptionUrl": "https://example.com/sub/sub_token_xxx",
    "subscriptionUrlMasked": "https://example.com/sub/****abcd"
  }
}
```

说明：

- 该接口用于详情页“复制链接”按钮。
- 需要登录且只能访问当前用户自己的输出订阅。
- 后端可记录一次安全审计日志，但日志不得写入完整 token。

## 6.5 更新输出订阅配置

```http
PUT /api/conversions/{id}
```

请求：

```json
{
  "name": "我的合并订阅",
  "sourceIds": ["src_123", "src_456"],
  "ruleId": "rule_123",
  "autoRenameNodes": true,
  "outputFormat": "clash_meta",
  "refreshNow": false
}
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "conv_123",
    "refreshed": false
  }
}
```

说明：

- `refreshNow=true` 表示保存后立即重新转换。
- `refreshNow=false` 表示仅保存配置，下次客户端拉取或手动刷新时生效。

## 6.6 手动刷新

```http
POST /api/conversions/{id}/refresh
```

成功：

```json
{
  "success": true,
  "data": {
    "nodeCount": 20,
    "sampleNodeNames": ["订阅名A-香港 01"],
    "lastSuccessAt": "2026-06-02T00:00:00Z"
  }
}
```

失败时返回转换错误码。

## 6.7 预览输出配置

```http
GET /api/conversions/{id}/preview
```

成功：

```json
{
  "success": true,
  "data": {
    "content": "{\n  \"outbounds\": []\n}",
    "outputFormat": "sing_box"
  }
}
```

说明：

- 若系统设置关闭预览，返回 `FORBIDDEN`。
- 只能预览当前用户自己的输出订阅。

## 6.8 下载输出配置

```http
GET /api/conversions/{id}/download
```

成功时返回文件：

```http
Content-Type: application/json
Content-Disposition: attachment; filename="my-subscription.json"
```

说明：

- 若系统设置关闭下载，返回 `FORBIDDEN`。
- Clash / Clash Meta 返回 YAML，Sing-Box 返回 JSON。

## 6.9 重置 token

```http
POST /api/conversions/{id}/rotate-token
```

请求：

```json
{
  "tokenDays": 90
}
```

成功：

```json
{
  "success": true,
  "data": {
    "subscriptionUrl": "https://example.com/sub/new_token_xxx",
    "subscriptionUrlMasked": "https://example.com/sub/****wxyz",
    "tokenExpiresAt": "2026-08-31T00:00:00Z",
    "tokenRotatedAt": "2026-06-02T00:00:00Z"
  }
}
```

说明：

- 请求体使用 `tokenDays`（自当前时间起的有效天数，整数），不传或传 `null` 表示永不过期；接口不接受 `tokenExpiresAt` 绝对时间。
- 旧 token 立即失效。
- 成功时允许返回完整新订阅链接。

## 6.10 修改 token 过期时间

```http
PUT /api/conversions/{id}/token-expiration
```

请求：

```json
{
  "tokenDays": 90
}
```

成功：

```json
{
  "success": true,
  "data": {
    "tokenExpiresAt": "2026-08-31T00:00:00Z",
    "tokenStatus": "active"
  }
}
```

说明：

- 请求体使用 `tokenDays`（自当前时间起的有效天数，整数），不传或传 `null` 表示永不过期；接口不接受 `tokenExpiresAt` 绝对时间。
- 不得超过系统设置中的 token 最大有效期。

## 6.11 删除输出订阅

```http
DELETE /api/conversions/{id}
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

说明：

- 删除后订阅链接立即失效。
- 数据库建议设置 `status=deleted`。

## 6.12 获取转换错误日志

```http
GET /api/conversions/{id}/logs
```

成功：

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "clog_xxx",
        "action": "refresh",
        "success": false,
        "errorCode": "FETCH_TIMEOUT",
        "errorKey": "errors.fetchTimeout",
        "errorParams": {},
        "nodeCount": null,
        "createdAt": "2026-06-02T00:00:00Z"
      }
    ],
    "page": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

## 7. 客户端订阅拉取接口

## 7.1 拉取订阅

```http
GET /sub/{token}
```

成功：

```http
HTTP/1.1 200 OK
Content-Type: application/x-yaml
Content-Disposition: attachment; filename="subscription.yaml"
X-UniSub-Output-Format: clash_meta
```

Body：

```yaml
mixed-port: 7890
allow-lan: true
mode: rule
proxies: []
proxy-groups: []
rules: []
```

token 无效或过期：

```http
HTTP/1.1 403 Forbidden
```

说明：

- 403 响应不得泄露 token 是否曾存在、用户信息或原始订阅 URL。
- 输出订阅缓存启用且未过期时直接返回缓存内容。
- 输出订阅缓存禁用、未命中或过期时进入生成程序；生成程序优先使用每个原始订阅独立的节点缓存。
- 成功响应附加 `X-UniSub-Output-Format` 响应头，标注实际输出格式（`clash` / `clash_meta` / `sing_box`）。
- 原始订阅拉取/解析失败且允许回退时，仅在当前数据库规则和模板的内容哈希与最近成功结果一致时返回旧配置；当前实现暂未附加 `X-Cache: stale` 一类标记响应头。
- 刷新失败且不允许回退时返回 502。
- 数据库规则或模板缺失、禁用、语法错误或引用错误时直接返回生成失败，不执行旧配置回退。
- 输出缓存按“输出格式 + 数据库规则内容 + 数据库模板内容”的内容哈希隔离，任一内容变化后旧缓存立即不可命中。

## 8. 订阅规则接口

以下接口均需要登录。

## 8.1 获取规则列表

```http
GET /api/rules
```

成功：

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "rule_sys",
        "name": "系统默认规则",
        "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择",
        "isSystem": true,
        "isDefault": true,
        "enabled": true,
        "createdAt": "2026-06-02T00:00:00Z",
        "updatedAt": "2026-06-02T00:00:00Z"
      }
    ],
    "page": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

说明：当前实现列表项与详情共用同一序列化逻辑，列表项也包含完整 `content` 字段，并统一带分页信息。

### 8.1.1 获取数据库系统默认规则

新建规则编辑页使用此接口加载数据库中的系统默认规则，不在前端保存默认 YAML。

```http
GET /api/rules/default
```

成功响应字段同单条规则详情。数据库中不存在启用且有效的系统默认规则时返回 `CONFIG_VALIDATION_FAILED`，前端展示错误且编辑器不填充任何硬编码内容。

## 8.2 创建规则

```http
POST /api/rules
```

请求：

```json
{
  "name": "我的规则",
  "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择"
}
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "rule_xxx",
    "name": "我的规则"
  }
}
```

说明：

- 保存前必须校验 YAML 和引用关系。
- 校验失败不保存。

## 8.3 获取规则详情

```http
GET /api/rules/{id}
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "rule_xxx",
    "name": "我的规则",
    "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择",
    "isSystem": false,
    "isDefault": false,
    "enabled": true
  }
}
```

## 8.4 更新规则

```http
PUT /api/rules/{id}
```

请求：

```json
{
  "name": "我的规则",
  "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择"
}
```

说明：

- 系统规则不能通过用户规则接口更新。
- 保存前必须校验。

## 8.5 删除规则

```http
DELETE /api/rules/{id}
```

若未被使用：

```json
{
  "success": true,
  "data": {}
}
```

若正在被使用（HTTP 409）：

```json
{
  "success": false,
  "error": {
    "code": "RULE_IN_USE",
    "messageKey": "errors.ruleInUse",
    "messageParams": {
      "count": 2
    },
    "details": {
      "usageCount": 2,
      "conversions": [
        {
          "id": "conv_123",
          "name": "我的合并订阅"
        }
      ]
    }
  }
}
```

## 8.6 校验规则内容

```http
POST /api/rules/validate
POST /api/rules/{id}/validate
```

请求：

```json
{
  "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择"
}
```

成功：

```json
{
  "success": true,
  "data": {
    "valid": true,
    "errors": []
  }
}
```

失败：

```json
{
  "success": true,
  "data": {
    "valid": false,
    "errors": [
      {
        "line": 5,
        "column": 1,
        "messageKey": "errors.ruleUnknownPolicyGroup",
        "messageParams": {
          "group": "OpenAI"
        }
      }
    ]
  }
}
```

说明：

- `POST /api/rules/validate` 用于新建规则时校验未保存内容。
- `POST /api/rules/{id}/validate` 用于编辑已有规则时校验内容。
- 校验接口本身成功时，即使内容无效也返回 `success=true`，通过 `valid=false` 表示校验失败。
- 校验错误不返回固定语言文案，前端使用 `messageKey` 和 `messageParams` 渲染。

## 8.7 预览规则生成结果

```http
POST /api/rules/preview
POST /api/rules/{id}/preview
```

请求：

```json
{
  "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择"
}
```

成功：

```json
{
  "success": true,
  "data": {
    "yaml": "mixed-port: 7890\n..."
  }
}
```

说明：

- `POST /api/rules/preview` 用于新建规则时预览未保存内容。
- `POST /api/rules/{id}/preview` 用于编辑已有规则时预览内容。

## 8.8 复制系统默认规则

```http
POST /api/rules/copy-default
```

请求：

```json
{
  "name": "系统默认规则 - 副本"
}
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "rule_xxx",
    "name": "系统默认规则 - 副本"
  }
}
```

## 9. 用户设置接口

## 9.1 获取用户设置

```http
GET /api/user/settings
```

成功：

```json
{
  "success": true,
  "data": {
    "locale": "zh-CN",
    "defaultRuleId": "rule_123",
    "defaultAutoRenameNodes": true,
    "filterKeywords": ["官网", "流量", "到期"],
    "keepKeywords": [],
    "renameRules": [
      {
        "pattern": "Hong Kong *",
        "replacement": "香港 *",
        "type": "wildcard"
      }
    ],
    "removeEmoji": true,
    "removeMultiplier": true,
    "removeInfoNodes": true
  }
}
```

说明：实际响应中还会额外返回 `id`、`userId`、`createdAt`、`updatedAt` 字段（本文档为简洁未列出）。

## 9.2 更新用户设置

```http
PUT /api/user/settings
```

请求：

```json
{
  "locale": "zh-CN",
  "defaultRuleId": "rule_123",
  "defaultAutoRenameNodes": true,
  "filterKeywords": ["官网", "流量", "到期"],
  "keepKeywords": [],
  "renameRules": [
    {
      "pattern": "Hong Kong *",
      "replacement": "香港 *",
      "type": "wildcard"
    }
  ],
  "removeEmoji": true,
  "removeMultiplier": true,
  "removeInfoNodes": true
}
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

校验：

- 默认规则必须是系统规则或当前用户自己的规则（当前已在后端实现）。

说明：关键词长度 1–32 字符、排除/保留关键词各最多 50 个属于前端表单层面的限制建议，当前后端 `UpdateUserSettingsSchema` 尚未对关键词数量和长度做强制校验。

## 10. 管理接口

以下接口均需要管理员权限。

## 10.1 获取系统默认规则

```http
GET /api/admin/system-rules
```

成功：

```json
{
  "success": true,
  "data": {
    "id": "rule_sys",
    "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择",
    "updatedAt": "2026-06-02T00:00:00Z"
  }
}
```

## 10.2 更新系统默认规则

```http
PUT /api/admin/system-rules
```

请求：

```json
{
  "content": "proxy-groups:\n  - name: 节点选择\n    type: select\n    include-all-proxies: true\nrules:\n  - MATCH,节点选择"
}
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

## 10.3 校验系统默认规则

```http
POST /api/admin/system-rules/validate
```

请求和响应同用户规则校验。

## 10.4 预览系统默认规则

```http
POST /api/admin/system-rules/preview
```

请求和响应同用户规则预览。

## 10.5 获取系统输出模板

系统按 `clash` / `clash_meta` / `sing_box` 三个平台分别保存独立模板，需要通过 `platform` query 参数指定（缺省时使用默认平台）。

接口只返回数据库记录。目标平台模板缺失、为空或无法解析时返回 `CONFIG_VALIDATION_FAILED`；不会返回代码或种子中的默认内容。

当前实现差异：`GET /api/admin/template` 尚未在接口层捕获 `TemplateValidationError`。数据库模板缺失或无效时，异常会由全局 500 处理器转换为 `SERVER_ERROR`，而不是本节要求的 `CONFIG_VALIDATION_FAILED`。这是待修复的实现偏差；文档规定的目标行为仍是返回配置校验失败，并且绝不返回硬编码或种子模板。

```http
GET /api/admin/template?platform=clash_meta
```

成功：

```json
{
  "success": true,
  "data": {
    "content": "mixed-port: 7890\nallow-lan: true\n...",
    "outputFormat": "clash_meta",
    "updatedAt": "2026-06-02T00:00:00Z"
  }
}
```

## 10.6 更新系统输出模板

```http
PUT /api/admin/template
```

请求需要带 `outputFormat` 指定所更新的平台：

```json
{
  "outputFormat": "clash_meta",
  "content": "mixed-port: 7890\nallow-lan: true\n..."
}
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

保存成功后立即清理全部输出订阅的 Redis 生成缓存；下一次拉取使用新模板内容哈希重新生成。更新系统默认规则时执行同样的全局失效；更新用户规则时只失效引用该规则的输出订阅缓存。

## 10.7 校验系统输出模板

```http
POST /api/admin/template/validate
```

请求同样需要带 `outputFormat`：

```json
{
  "outputFormat": "sing_box",
  "content": "{\"outbounds\": []}"
}
```

说明：`outputFormat=sing_box` 校验 JSON 语法，`clash` / `clash_meta` 校验 YAML 语法。响应格式同规则校验。

## 10.8 预览系统输出模板

```http
POST /api/admin/template/preview
```

请求同样需要带 `outputFormat`。响应：

```json
{
  "success": true,
  "data": {
    "content": "mixed-port: 7890\n...",
    "outputFormat": "clash_meta"
  }
}
```

说明：字段名为 `content`（不是 `yaml`），`outputFormat=sing_box` 时返回 JSON 字符串。

## 10.9 获取系统设置

```http
GET /api/admin/settings
```

成功：

```json
{
  "success": true,
  "data": {
    "siteName": "UniSub",
    "siteSubtitle": "订阅转换工具",
    "siteUrl": "",
    "outputCacheTtlSeconds": 86400,
    "requestTimeoutSeconds": 15,
    "maxSubscriptionSizeMb": 5,
    "maxNodeCount": 500,
    "fallbackToLastSuccess": true,
    "allowYamlPreview": true,
    "allowYamlDownload": true,
    "defaultTokenDays": 90,
    "maxTokenDays": 365,
    "defaultLocale": "zh-CN",
    "supportedLocales": ["zh-CN"]
  }
}
```

说明：`siteUrl` 为网站对外访问地址，留空时使用当前请求的 `http(s)://host`。

## 10.10 更新系统设置

```http
PUT /api/admin/settings
```

请求：

```json
{
  "siteName": "UniSub",
  "siteSubtitle": "订阅转换工具",
  "siteUrl": "",
  "outputCacheTtlSeconds": 86400,
  "requestTimeoutSeconds": 15,
  "maxSubscriptionSizeMb": 5,
  "maxNodeCount": 500,
  "fallbackToLastSuccess": true,
  "allowYamlPreview": true,
  "allowYamlDownload": true,
  "defaultTokenDays": 90,
  "maxTokenDays": 365,
  "defaultLocale": "zh-CN",
  "supportedLocales": ["zh-CN"]
}
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

校验：

- `siteName` 必填，去除首尾空白后 1–64 字符。
- `siteSubtitle` 可为空，去除首尾空白后最多 160 字符。

## 10.11 获取系统转换记录

```http
GET /api/admin/conversions
```

成功：

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "conv_123",
        "name": "我的合并订阅",
        "user": {
          "id": "usr_xxx",
          "username": "admin"
        },
        "nodeCount": 20,
        "outputFormat": "sing_box",
        "tokenDisplay": "****abcd",
        "lastSuccessAt": "2026-06-02T00:00:00Z",
        "lastErrorCode": null,
        "lastErrorKey": null,
        "status": "active"
      }
    ],
    "page": 1,
    "pageSize": 20,
    "total": 1
  }
}
```

说明：

- 管理端列表也不得返回完整 token 或完整原始订阅 URL。
- 当前实现响应中不含 `tokenStatus`、`lastErrorParams` 字段，多返回一个 `outputFormat` 字段。

## 10.12 管理员获取完整订阅链接

```http
GET /api/admin/conversions/{id}/subscription-link
```

成功：

```json
{
  "success": true,
  "data": {
    "subscriptionUrl": "https://example.com/sub/sub_token_xxx",
    "subscriptionUrlMasked": "https://example.com/sub/****abcd"
  }
}
```

## 10.13 管理员重置 token

```http
POST /api/admin/conversions/{id}/rotate-token
```

请求和响应同用户重置 token。

## 10.14 管理员删除转换记录

```http
DELETE /api/admin/conversions/{id}
```

成功：

```json
{
  "success": true,
  "data": {}
}
```

## 11. 健康检查接口

## 11.1 健康检查

```http
GET /api/health
```

成功：

```json
{
  "success": true,
  "data": {
    "status": "ok"
  }
}
```

说明：

- 无需登录。
- 不返回数据库连接串、密钥、版本路径等敏感信息。

## 12. 前后端联调注意事项

1. 前端所有 `/api/**` 请求都应携带 Cookie。
2. 401 时前端提示登录过期并跳转 `/login`。
3. 403 时前端提示无权操作，不自动跳转，管理员页面除外。
4. 创建和重置 token 响应中允许出现完整订阅链接。
5. 详情页复制完整订阅链接必须调用 `GET /api/conversions/{id}/subscription-link`。
6. 原始订阅 URL 创建或更新后，后端不得在响应中回显完整值。
7. YAML 下载接口返回文件，不使用通用 JSON 响应。
8. `/sub/{token}` 不使用通用 JSON 响应，直接返回 YAML 或最小化错误响应。
