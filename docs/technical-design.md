# UniSub 技术方案

## 1. 方案目标

本文档基于 `docs/requirements.md` 与 `docs/interaction-design.md`，给出 UniSub 第一版的技术实现方案。

当前已明确的大方向：

- 后端：Flask。
- 前端：Vue。
- 产品形态：个人部署的 Web 工具。
- 当前版本：单管理员账户，但数据模型、权限模型预留多用户扩展能力。

本文档已合并第一轮技术取舍确认。后续若出现新的架构取舍，再单独列为待确认项。

## 2. 总体架构

```mermaid
flowchart LR
  Browser["浏览器 / Vue 前端"] --> Api["Flask API"]
  Client["Clash / Mihomo / OpenClash 客户端"] --> SubApi["GET /sub/{token}"]
  SubApi --> Api
  Api --> DB["关系型数据库"]
  Api --> OutputCache["Redis 输出订阅缓存"]
  Api --> NodeCache["Redis 原始节点缓存"]
  Api --> Fetcher["安全拉取模块"]
  Fetcher --> Remote["原始机场订阅 URL"]
  Api --> Converter["解析 / 合并 / 生成模块"]
  Converter --> DB
```

核心设计：

- Web 管理端全部走登录态 Cookie。
- 客户端订阅拉取接口 `/sub/{token}` 不依赖登录态，只校验订阅 token。
- 原始订阅 URL 加密存储，业务接口和日志不暴露完整 URL。
- 订阅转换以“输出订阅配置”为核心：保存选中的原始订阅、规则、自动重命名配置、token 和最近一次成功生成的 YAML。
- `/sub/{token}`、预览和下载接口优先读取输出缓存；未命中时进入生成程序。
- 生成程序逐个读取原始订阅的节点缓存；只有节点缓存未命中时才拉取并解析对应原始订阅。

## 3. 技术栈建议

### 3.1 后端

建议使用：

- Python 3.12。
- Flask：HTTP API 与服务入口。
- SQLAlchemy：ORM 与数据访问层。
- Alembic：数据库迁移。
- SQLite / MySQL 数据库驱动：SQLite 使用 Python 标准库驱动，MySQL 可使用 PyMySQL 或 mysqlclient。
- Flask-Login 或自定义 session 中间件：后台登录态。
- Werkzeug password hashing 或 Passlib：密码 hash。
- cryptography：原始订阅 URL 加密。
- PyYAML / ruamel.yaml：YAML 解析、校验与输出。
- Pydantic：请求参数与内部 DTO 校验。
- httpx：远程订阅拉取，支持超时、重定向控制、流式读取大小限制。
- pytest：单元测试与接口测试。

说明：

- Flask 只负责 HTTP 层和应用装配。
- 订阅解析、节点清洗、YAML 生成、安全拉取应做成独立服务模块，避免业务逻辑散落在路由中。
- 所有用户可见错误统一通过错误码映射，内部日志记录更详细上下文但必须脱敏。

### 3.2 前端

建议使用：

- Vue 3。
- Vite。
- TypeScript。
- Vue Router。
- Pinia。
- vue-i18n：前端多语言资源与运行时切换。
- Axios 或 Fetch 封装。
- 轻量 YAML 文本编辑器：规则和模板编辑使用普通文本编辑能力即可，不引入 Monaco Editor 这类完整代码编辑器。

前端职责：

- 路由守卫：初始化、登录、管理员权限。
- 多语言渲染：按用户设置、本地选择、浏览器语言和系统默认语言决定当前语言。
- 表单基础校验：必填、URL 格式、密码一致性。
- 敏感信息展示控制：URL 和 token 始终脱敏展示。
- 管理页面状态：加载、错误、空状态、确认对话框。

### 3.3 已确认技术约束

第一版按以下约束实现：

| 项目 | 已确认方案 | 说明 |
| --- | --- | --- |
| 数据库 | 支持 SQLite 或 MySQL | 通过 SQLAlchemy 适配，默认开发环境可使用 SQLite，生产可切换 MySQL |
| 后台刷新机制 | 客户端请求时刷新 | 第一版不引入后台定时刷新任务 |
| 前端组件库 | 不指定 | 可按实现需要选择或自研轻量组件，技术方案不绑定具体 UI 库 |
| token 明文复制策略 | 允许详情页后续再次复制完整订阅链接 | token 明文保存在数据库中，无需加密；页面文本和日志仍需脱敏 |
| 初始化方式 | 命令行初始化（`uv run flask --app run init-admin`） | 部署时由管理员执行，不提供页面初始化；已初始化后不再重复创建管理员 |
| YAML 编辑器 | 轻量文本编辑器 | 支持校验、预览和错误提示即可 |

## 4. 后端分层设计

建议目录结构：

```text
backend/
  app/
    __init__.py
    config.py
    extensions.py
    cli.py            # 命令行命令：init-admin、setup-status
    models/
    api/
      auth.py
      setup.py        # 仅 GET /api/setup/status（只读状态）
      source_subscriptions.py
      conversions.py
      rules.py
      user_settings.py
      admin.py
      subscription_output.py
    services/
      auth_service.py
      setup_service.py
      crypto_service.py
      token_service.py
      source_subscription_service.py
      conversion_service.py
      rule_service.py
      template_service.py
      yaml_generator.py
      node_pipeline.py
      safe_fetcher.py
      ssrf_guard.py
    parsers/
      base64_list.py
      clash_yaml.py
      singbox_json.py
      protocols/
        ss.py
        vmess.py
        vless.py
        trojan.py
    schemas/
    errors.py
    logging.py
  migrations/
  tests/
```

分层规则：

- `api/`：只做鉴权、参数绑定、调用 service、返回响应。
- `services/`：业务流程编排。
- `parsers/`：订阅格式识别、协议解析、节点标准化。
- `models/`：数据库模型。
- `schemas/`：请求、响应和内部数据结构校验。

## 5. 核心业务流程

### 5.1 初始化流程

初始化由管理员在部署服务器时通过命令行完成，前端不提供初始化页面。

1. 管理员在后端目录执行 `uv run flask --app run init-admin`（注册于 `app/cli.py`，由 `create_app` 通过 `register_cli(app)` 挂载）。
2. 命令交互式提示输入管理员用户名（3–32 字符，仅字母数字下划线）与密码（≥ 8 字符，需确认）；也可用 `--username` / `--password` 选项非交互式传入。
3. 命令调用 `setup_service.is_initialized()` 检查是否已有可用管理员；若已初始化则报错退出。
4. 调用 `setup_service.initialize_system()` 写入：
   - 默认管理员账户。
   - 从 `backend/app/seeds/default_rule.yaml` 校验并复制的系统默认规则。
   - 从 `backend/app/seeds/templates/` 校验并复制的三种系统输出模板。
   - 系统默认设置。
5. 另提供 `uv run flask --app run setup-status` 查询初始化状态。

前端首次加载时调用 `GET /api/setup/status`；`initialized: false` 时跳转登录页并提示需由管理员通过命令行初始化，不渲染任何初始化表单。系统不再提供 `POST /api/setup/init` 接口。若数据库中已存在可用管理员账户，初始化命令不得重复创建管理员。

种子文件只在首次初始化或管理员显式执行 `uv run flask --app run install-missing-seeds` 时读取。补装命令只插入缺失记录，不覆盖现有数据库内容。应用启动阶段不再迁移、修复或回填规则与模板，运行时配置生成也不得读取种子文件。

### 5.2 登录认证流程

- 登录成功后写入 HttpOnly Cookie。
- Cookie 设置 `SameSite=Lax`。
- 生产环境启用 `Secure`。
- 后端 API 统一通过认证中间件校验 session。
- 密码只保存 hash。
- 登录失败不区分用户名不存在和密码错误。

建议补充：

- 后端也实现登录失败频率限制，前端的 60 秒禁用只作为体验层保护。

### 5.3 原始订阅保存流程

1. 用户提交订阅名、订阅 URL、User Agent。
2. 后端校验：
   - 当前用户登录。
   - URL 合法且仅允许 `http` / `https`。
   - 同用户下订阅名唯一或至少返回冲突提示。
3. 计算 URL hash。
4. 使用服务端密钥加密保存完整 URL。
5. API 响应只返回脱敏摘要，不返回完整 URL。

### 5.4 安全拉取流程

1. 解密原始订阅 URL。
2. 校验 scheme。
3. 解析 DNS。
4. 拒绝内网、回环、本地链路、metadata 地址。
5. 使用 httpx 发起请求：
   - 设置超时。
   - 限制最大响应大小。
   - 限制重定向次数。
6. 每次重定向后重新执行 SSRF 校验。
7. 返回响应内容给解析模块。

实现注意：

- 不在日志记录完整 URL、完整 token、敏感 query。
- User Agent 只在请求层使用，错误日志中截断或脱敏。
- 响应体大小限制：优先通过 `Content-Length` 响应头做前置判断；当前实现（`safe_fetcher.py`）未启用流式读取，会先完整下载响应体到内存后再校验实际字节数是否超限，因此对未提供 `Content-Length` 的响应，超限拦截发生在下载完成之后而非边读边中断。后续如需严格边读边中断，需要改为流式读取。

### 5.5 订阅格式识别与节点提取

识别顺序建议：

1. 尝试按 YAML 解析，若存在 `proxies`，按 Clash / Mihomo 节点提取。
2. 尝试按 JSON 解析，若存在 `outbounds`，按 Sing-box 节点提取。
3. 尝试按明文协议 URL 列表解析。
4. 尝试 Base64 解码后再按协议 URL 列表解析。

节点统一转换为内部结构（普通 dict，非独立类）：

```text
ProxyNode
  name
  type
  server
  port
  cipher
  password
  uuid
  tls
  sni
  network
  ws_opts
  grpc_opts
  reality_opts
  raw
  sing_box_raw    # 仅当节点来自 Sing-box JSON 解析时存在，其余来源不含该 key
```

协议支持：

- `ss://`
- `vmess://`
- `vless://`
- `trojan://`
- `anytls://`
- `hysteria://` / `hy://`
- `hysteria2://` / `hy2://`
- `tuic://`
- `mierus://`

说明：检测器同时注册了 `mieru://` 前缀，但解析函数会主动拒绝该前缀（提示改用 `mierus://`），因此 `mieru://` 链接会被识别为已知协议但解析失败、节点被丢弃，实际可用的只有 `mierus://`。

此外，Clash / Mihomo YAML 解析器和 Clash 系列输出格式还额外支持 `ssr` 类型节点的原样读取与透传（不做协议参数解析，仅保留原始字段），Sing-box 解析与输出均不支持 `ssr`。

明确忽略：

- 原始订阅中的 `rules`。
- 原始订阅中的 `proxy-groups`。
- 原始订阅中的 `dns`。
- 原始订阅中的 `rule-providers`。
- Sing-box 原始订阅中的 `route` / `routing`。

### 5.6 节点处理流水线

建议统一使用如下顺序：

1. 解析得到原始节点。
2. 按用户设置过滤信息节点、排除关键词、保留关键词。
3. 应用用户级重命名规则。
4. 应用清洗项：移除 emoji、移除倍率信息、移除多余空格、统一地区名称。
5. 若输出订阅启用自动重命名，改为 `订阅名-节点名称`。
6. 做最终唯一性检查和冲突处理。
7. 生成 `proxies` / `proxy-groups` 时统一使用冲突处理后的最终节点名（YAML 生成阶段直接按最终节点名构建策略组的 `proxies` 列表，而非对已生成内容做二次回写）。

冲突处理：

- 只修改冲突节点，未冲突节点名称保持原样。
- 当前实现（`node_pipeline.resolve_name_conflicts()`）统一追加序号（如 `节点名 #2`）来消解冲突，不区分是否开启自动重命名，也不做“优先追加来源订阅名”这一步。

### 5.7 多平台配置生成流程

输入：

- 合并后的节点列表。
- 数据库中目标平台对应的系统输出模板。
- 数据库中当前输出订阅选择的规则文档；未显式选择时使用数据库系统默认规则。
- 用户设置。

输出：

- Clash 兼容 YAML。
- Clash Meta / Mihomo / OpenClash 兼容 YAML。
- Sing-Box JSON。

生成规则：

- `proxies` 来自节点列表。
- `proxy-groups` 来自当前规则文档，只保留 `rules` 实际引用的组及其依赖组。
- `include-all-proxies` 及其筛选字段在生成时展开为冲突处理后的真实节点名。
- `rule-providers` 来自当前规则文档，只保留实际引用的提供器。
- `rules` 来自数据库中当前输出订阅选择的规则文档或数据库系统默认规则文档。
- Sing-Box 输出将常用 Clash 规则映射为 `route.rules`，`MATCH` 映射为 `route.final`。
- 校验规则和策略组引用关系后再保存。
- 生成器不创建默认策略组、地区分类、规则提供器或分流规则；这些内容必须在数据库规则文档中声明。
- 数据库规则或模板缺失、禁用或校验失败时抛出 `CONFIG_VALIDATION_FAILED`，生成失败，不读取 Python 常量或种子文件回退。
- 每次读取输出缓存前，按“输出格式 + 数据库规则内容 + 数据库模板内容”计算 SHA-256 依赖哈希。哈希变化即缓存未命中，确保数据库定义变化后旧配置不会继续返回。

### 5.8 `/sub/{token}` 自动刷新流程

1. hash token 后查询转换记录。
2. 校验：
   - token 存在。
   - 未过期。
   - 转换记录有效。
3. 输出缓存启用且未过期：返回缓存内容。
4. 输出缓存禁用、未命中或已过期：
   - 逐个读取绑定原始订阅的节点缓存。
   - 节点缓存未命中时，拉取并解析该原始订阅，按其独立 TTL 写入节点缓存。
   - 对节点执行过滤、重命名并生成目标格式配置。
   - 成功则更新 `last_yaml`、节点数、刷新时间。
   - 原始订阅拉取或解析失败时，只有系统允许回退且最近成功结果的规则/模板依赖哈希与当前数据库完全一致，才返回旧配置。

数据库规则或模板缺失、禁用、语法错误或引用错误属于定义错误，始终直接失败，不进入旧配置回退。规则或模板通过管理接口保存后同时主动清理受影响的 Redis 输出缓存；内容哈希校验还可防止绕过应用直接修改数据库后命中旧缓存。

第一版只做客户端请求时刷新，后台定时刷新延后。允许源站故障回退时，建议在响应头加 `X-Cache: stale`，用于排查客户端拿到的是旧缓存。

## 6. 数据模型设计

建议保持需求文档中的多用户预留模型，并补充部分字段。

### 6.1 users

```text
id
username
password_hash
role
status
created_at
updated_at
```

约束：

- `username` 唯一。
- `role` 预留 `admin` / `user`。
- 当前版本不开放注册。

### 6.2 subscription_rules

```text
id
user_id
name
content
is_default
is_system
enabled
created_at
updated_at
```

约束：

- 系统规则 `is_system=true`，可不绑定用户。
- 用户规则必须绑定 `user_id`。
- 删除规则前检查是否被转换记录引用。

### 6.3 source_subscriptions

```text
id
user_id
name
source_url_hash
source_url_encrypted
url_display
user_agent
enabled
last_fetch_at
last_error_code
last_error_key
last_error_params
last_error_message
created_at
updated_at
```

说明：

- `url_display` 只保存域名 + 脱敏摘要，便于列表展示。
- 完整 URL 只存在于加密字段。
- `last_error_key` 和 `last_error_params` 用于前端多语言展示。
- `last_error_message` 仅作为脱敏内部排查摘要，不作为前端展示文案。

### 6.4 conversions

```text
id
user_id
name
rule_id
auto_rename_nodes
output_format
token_hash
token_display
token_plain
token_expires_at
node_count
last_yaml
last_node_names
last_success_at
last_refresh_at
last_error_code
last_error_key
last_error_params
last_error_message
token_rotated_at
status
created_at
updated_at
```

说明：

- `token_hash` 用于 `/sub/{token}` 校验查询。
- `token_plain` 明文保存完整 token，用于详情页后续再次复制完整订阅链接。
- `token_display` 用于列表和详情页脱敏展示。
- 虽然 token 明文保存，API 响应、页面文本和日志仍不得常规展示完整 token；完整 token 只在复制动作或创建 / 重置后的明确展示流程中使用。
- `last_error_key` 和 `last_error_params` 用于前端多语言展示。
- `last_error_message` 仅作为脱敏内部排查摘要，不作为前端展示文案。

### 6.5 conversion_sources

建议使用关联表替代在 `conversions.source_subscription_ids` 中保存 JSON 数组：

```text
id
conversion_id
source_subscription_id
sort_order
created_at
```

原因：

- 更容易做权限校验、关联查询和删除影响分析。
- 后续多用户和管理端统计更清晰。

### 6.6 user_settings

```text
id
user_id
locale
default_rule_id
default_auto_rename_nodes
filter_keywords
keep_keywords
rename_rules
remove_emoji
remove_multiplier
remove_info_nodes
created_at
updated_at
```

说明：

- 关键词、重命名规则可以用 JSON 保存。

### 6.7 system_configs

```text
key
value
updated_at
```

保存：

- 网站名。
- 网站副标题说明。
- 网站对外访问地址（`site_url`，为空时使用当前请求 host）。
- 系统输出模板（按 `clash` / `clash_meta` / `sing_box` 三个平台分别保存独立 key）。
- 默认界面语言。
- 支持的界面语言列表。
- 缓存有效期。
- 请求超时。
- 最大订阅大小。
- 单次最大节点数量。
- token 默认有效期和最大有效期。

说明：系统默认规则不保存在 `system_configs` 中，而是作为 `subscription_rules` 表的一条记录（`is_system=true`、`is_default=true`、`user_id=null`）。系统输出模板和系统默认规则都是配置生成时的数据库唯一来源。
- 是否允许预览 / 下载。
- 刷新失败是否回退。

### 6.8 conversion_logs

```text
id
conversion_id
user_id
action
success
error_code
error_key
error_params
error_message
node_count
created_at
```

说明：

- 用于详情页错误记录和管理员排查。
- `error_key` 和 `error_params` 用于前端多语言展示。
- `error_message` 仅作为脱敏内部排查摘要，不作为前端展示文案。

## 7. API 设计补充

需求文档中的 API 基本可直接采用，建议补充：

```http
GET /api/i18n/config
POST /api/conversions/{id}/refresh
PUT /api/conversions/{id}
DELETE /api/conversions/{id}
POST /api/admin/template/validate
POST /api/admin/template/preview
POST /api/admin/rules/validate
POST /api/admin/rules/preview
```

统一响应建议：

成功：

```json
{
  "success": true,
  "data": {}
}
```

失败：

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

- `messageKey` 和 `messageParams` 面向前端 i18n 渲染。
- `details` 不包含完整 URL、完整 token 或密文。
- 所有列表接口默认分页，避免未来多用户扩展后响应过大。

## 8. 前端设计方案

建议目录结构：

```text
frontend/
  src/
    main.ts
    i18n/
      index.ts
      locales/
        zh-CN.ts
    router/
    stores/
      auth.ts
      setup.ts
      settings.ts
    api/
      client.ts
      auth.ts
      setup.ts
      sources.ts
      conversions.ts
      rules.ts
      admin.ts
    layouts/
      AuthLayout.vue
      AppLayout.vue
      AdminLayout.vue
    pages/
      setup/
      login/
      sources/
      conversions/
      rules/
      settings/
      admin/
    components/
      SensitiveText.vue
      ConfirmDialog.vue
      YamlEditor.vue
      ErrorAlert.vue
      EmptyState.vue
```

### 8.1 路由守卫

前端启动时先请求：

- `GET /api/setup/status`
- `GET /api/auth/me`
- `GET /api/i18n/config`

按交互设计执行：

- 未初始化重定向 `/setup`。
- 已初始化访问 `/setup` 重定向 `/login`。
- 未登录访问 `/app/*` 重定向 `/login`。
- 已登录访问 `/login` 重定向 `/app/conversions`。
- 非管理员访问 `/app/admin/*` 展示 403。

### 8.2 多语言实现

语言来源优先级：

1. 用户设置中的 `locale`。
2. 登录前本地保存的语言选择。
3. 浏览器 `Accept-Language`。
4. 系统默认语言。

实现要求：

- 初始化页和登录页也必须加载 i18n 配置并支持语言切换。
- API 错误通过 `error.messageKey` 和 `error.messageParams` 渲染，不直接展示后端固定文案。
- 表单校验、Toast、空状态、确认对话框、错误记录均使用 i18n key。
- 用户自定义内容不翻译，例如订阅名、规则名、节点名。
- YAML 输出不做语言翻译。

### 8.3 页面实现重点

原始订阅：

- 列表不展示完整 URL。
- 编辑时 URL 不回显完整值，用户修改时必须重新输入。
- 强制刷新展示节点类型和节点数。

输出订阅：

- 新建两步表单。
- 详情页分 Tab。
- 创建和重置 token 时一次性展示完整链接。
- 列表和详情常规展示使用脱敏 token。

规则管理：

- YAML 编辑器支持校验和预览。
- 系统规则只读，可复制。
- 删除前展示被使用的输出订阅。

用户设置：

- 关键词 Tag 输入。
- 重命名规则可排序。
- 保存时统一提交。

管理设置：

- 网站名和副标题说明通过系统设置维护，并由公开配置接口提供给前端品牌展示。
- 系统模板、系统默认规则使用 YAML 编辑器。
- 管理端转换记录只读查看敏感信息。

## 9. 安全方案

### 9.1 认证与会话

- HttpOnly Cookie。
- `SameSite=Lax`。
- 生产环境 `Secure=true`。
- session 过期时间由配置控制。
- 后端统一鉴权，不信任前端路由守卫。

### 9.2 密钥与加密

必须配置：

```env
SECRET_KEY=
SUBSCRIPTION_ENCRYPTION_KEY=
```

建议：

- `SECRET_KEY` 用于 session 签名。
- `SUBSCRIPTION_ENCRYPTION_KEY` 用于加密原始订阅 URL。
- 两者不得共用。
- 启动时校验生产环境不能使用默认密钥。

### 9.3 token 存储

第一版确认：

- 数据库保存 `token_hash` 用于校验。
- 数据库保存 `token_plain` 明文 token，用于详情页后续再次复制完整订阅链接。
- 页面展示 `token_display`。
- 日志和普通 API 响应不得输出完整 token。

### 9.4 SSRF 防护

必须禁止：

- localhost。
- `127.0.0.0/8`。
- `10.0.0.0/8`。
- `172.16.0.0/12`。
- `192.168.0.0/16`。
- `169.254.0.0/16`。
- `::1`。
- `fc00::/7`。
- `fe80::/10`。
- 云服务器 metadata 地址。

实现要求：

- 请求前 DNS 解析和 IP 校验。
- 重定向后重新校验。
- 限制协议、超时、响应大小、重定向次数。

### 9.5 日志脱敏

日志中禁止出现：

- 完整原始订阅 URL。
- 完整 token。
- 加密后的 URL 密文。
- 敏感 query 参数。
- 完整 User Agent 中疑似 token 的内容。

## 10. 测试策略

### 10.1 单元测试

重点覆盖：

- URL 校验和 SSRF 防护。
- Base64 兼容解码。
- 协议解析：ss / vmess / vless / trojan / anytls / hysteria /
  hysteria2 / tuic / mieru。
- 跨格式字段守恒：Reality Flow、TLS/uTLS/ALPN、SS 插件、端口跳跃、
  QUIC 混淆和常用传输参数。
- Clash / Mihomo YAML 节点提取。
- Sing-box JSON 节点提取。
- 节点过滤、重命名、冲突处理。
- YAML 生成和规则引用校验。
- 数据库系统默认规则不存在、被禁用或内容损坏时，配置生成直接失败且不读取种子或代码常量回退。
- 数据库目标平台模板不存在、为空或格式错误时，配置生成直接失败且不使用空模板回退。
- Clash / Clash Meta 与 Sing-Box 的规则类型转换；Sing-Box 遇到不支持的规则类型、非法端口或缺失的规则提供器定义时必须失败。
- 规则或模板内容变化后，生成定义 SHA-256 随之变化，旧 Redis 输出缓存不能命中。
- 最近成功配置的定义哈希与当前数据库不一致时，即使允许源站故障回退，也不得返回旧配置。
- token 生成、hash、过期、重置。

### 10.2 接口测试

重点覆盖：

- 初始化流程。
- 登录 / 退出 / 当前用户。
- 当前用户数据隔离。
- 创建原始订阅时不返回完整 URL。
- 创建输出订阅。
- 预览和下载权限。
- `/sub/{token}` 有效、无效、过期、缓存、回退。
- `/sub/{token}` 在数据库规则/模板缺失或无效时返回生成失败，不得进入旧配置回退。
- 更新用户规则只失效引用该规则的输出缓存；更新系统默认规则或任一系统模板失效全部输出缓存。
- `GET /api/rules/default` 只返回数据库系统默认规则，缺失或无效时返回配置校验失败。
- 管理员接口权限。

### 10.3 前端测试

第一版可优先做：

- 路由守卫。
- 关键表单校验。
- API 错误码到用户提示的映射。
- token 重置的一次性展示交互。

## 11. MVP 实施顺序

建议按以下阶段推进：

1. 项目脚手架：Flask 后端、Vue 前端、统一配置、开发启动方式。
2. 数据库模型与迁移：用户、规则、原始订阅、输出订阅、日志、配置。
3. 初始化与登录：管理员初始化、session、路由守卫。
4. 系统默认规则和模板：初始化写入、校验、管理接口。
5. 原始订阅管理：加密保存、脱敏展示、独立节点缓存与强制刷新。
6. 安全拉取与 SSRF 防护。
7. 解析模块：Base64、协议 URL、Clash / Mihomo、Sing-box。
8. 节点处理流水线：过滤、清洗、重命名、冲突处理。
9. YAML 生成：模板、策略组、规则合成、校验。
10. 输出订阅：创建、详情、预览、下载、刷新。
11. `/sub/{token}`：token 校验、缓存、请求时刷新、失败回退。
12. 用户规则与用户设置。
13. 管理员设置与系统转换记录。
14. 完整错误诊断、日志脱敏、测试补齐。

## 12. 已确认取舍

当前第一轮技术取舍已确认：

1. 数据库支持 SQLite 或 MySQL。
2. 第一版采用客户端请求时刷新，不做后台定时刷新。
3. 前端组件库不指定。
4. 详情页允许后续再次复制完整订阅链接，token 明文保存，无需加密。
5. 初始化通过命令行完成（`uv run flask --app run init-admin`），不提供页面初始化。
6. 规则和模板编辑器使用轻量文本编辑器。

后续新增待确认项时，在本节继续追加。
