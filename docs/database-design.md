# UniSub 数据库设计文档

## 1. 设计目标

UniSub 第一版数据库需要支持个人部署、单管理员使用，并在数据模型上预留多用户扩展能力。

已确认约束：

- 数据库支持 SQLite 或 MySQL。
- 后端通过 SQLAlchemy 访问数据库。
- 当前版本默认只允许一个管理员账户。
- 用户、规则、原始订阅、输出订阅、转换日志均按用户维度建模。
- 原始订阅 URL 加密保存。
- 订阅 token 明文保存，无需加密，以支持详情页后续再次复制完整订阅链接。
- 列表、普通详情响应和日志不得展示完整原始订阅 URL 或完整 token。
- 支持多语言，用户语言偏好保存到用户设置，系统默认语言和支持语言列表保存到系统配置。

## 2. 通用约定

### 2.1 主键

所有业务表主键统一使用字符串 ID。

建议格式：

| 表 | ID 前缀示例 |
| --- | --- |
| users | `usr_` |
| subscription_rules | `rule_` |
| source_subscriptions | `src_` |
| conversions | `conv_` |
| conversion_sources | `csrc_` |
| user_settings | `uset_` |
| conversion_logs | `clog_` |

ID 可由后端使用安全随机值生成，例如 `prefix + secrets.token_urlsafe(16)`。

### 2.2 时间字段

所有时间字段统一保存 UTC 时间。

通用字段：

```text
created_at
updated_at
```

建议：

- SQLite 使用 `DateTime`。
- MySQL 使用 `DATETIME(6)`。
- 后端 API 输出 ISO 8601 字符串。

### 2.3 JSON 字段

需要保存数组或对象的字段使用 JSON 语义。

兼容策略：

- MySQL 使用 `JSON` 类型。
- SQLite 使用 `TEXT` 保存 JSON 字符串，由 SQLAlchemy TypeDecorator 或业务层统一序列化。

涉及字段：

- `user_settings.filter_keywords`
- `user_settings.keep_keywords`
- `user_settings.rename_rules`
- `source_subscriptions.last_error_params`
- `conversions.last_error_params`
- `conversions.last_node_names`
- `system_configs.value`
- `conversion_logs.error_params`

### 2.4 软删除

第一版建议不做全局软删除，只对存在“失效但保留历史”语义的数据使用状态字段。

建议：

- `users.status` 控制用户启用 / 禁用。
- `conversions.status` 控制输出订阅有效 / 删除 / 禁用。
- `source_subscriptions.enabled` 控制原始订阅启用状态。
- 删除规则、原始订阅、日志可物理删除，但删除前必须做引用检查。

## 3. 表结构

## 3.1 users

用户表。当前版本默认只有一个管理员账户，但保留多用户字段。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| id | string(32) | 是 | - | 主键 |
| username | string(64) | 是 | - | 登录用户名 |
| password_hash | string(255) | 是 | - | 密码 hash |
| role | string(20) | 是 | `user` | `admin` / `user` |
| status | string(20) | 是 | `active` | `active` / `disabled` |
| created_at | datetime | 是 | now | 创建时间 |
| updated_at | datetime | 是 | now | 更新时间 |

约束与索引：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| PK | id | 主键 |
| UNIQUE | username | 用户名唯一 |

说明：当前实现未对 `role`、`status` 建立数据库索引，第一版数据量小，暂不影响查询性能。

实现规则：

- 密码不得明文保存。
- 当前版本不开放普通用户注册。
- 初始化时如果已存在 `role=admin` 用户，不再创建默认管理员。

## 3.2 subscription_rules

订阅规则表，保存系统默认规则和用户自定义规则。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| id | string(32) | 是 | - | 主键 |
| user_id | string(32) | 否 | null | 所属用户，系统规则可为空 |
| name | string(128) | 是 | - | 规则名称 |
| content | text | 是 | - | YAML 规则内容 |
| is_default | boolean | 是 | false | 是否为用户默认规则标记 |
| is_system | boolean | 是 | false | 是否系统规则 |
| enabled | boolean | 是 | true | 是否启用 |
| created_at | datetime | 是 | now | 创建时间 |
| updated_at | datetime | 是 | now | 更新时间 |

约束与索引：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| PK | id | 主键 |
| FK | user_id -> users.id（`ON DELETE CASCADE`） | 用户规则归属 |

说明：当前实现未对 `user_id`、`is_system`、`is_default` 等组合建立数据库索引，均为普通列。

实现规则：

- 系统规则 `is_system=true`，前台只读展示，可复制为用户规则。
- 用户只能编辑自己的 `is_system=false` 规则。
- 删除规则前检查 `conversions.rule_id` 是否引用该规则。
- 若删除的是用户默认规则，用户设置应回退到系统默认规则。

## 3.3 source_subscriptions

原始机场订阅表。保存用户维护的原始订阅信息。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| id | string(32) | 是 | - | 主键 |
| user_id | string(32) | 是 | - | 所属用户 |
| name | string(128) | 是 | - | 用户自定义订阅名 |
| source_url_hash | string(64) | 是 | - | 原始 URL hash |
| source_url_encrypted | text | 是 | - | 加密后的完整 URL |
| url_display | string(255) | 是 | - | 域名 + 脱敏摘要 |
| user_agent | string(512) | 否 | null | 自定义 User Agent，null 表示 None |
| enabled | boolean | 是 | true | 是否启用 |
| node_cache_ttl_seconds | integer | 是 | 86400 | 已解析节点缓存时间，范围 600–604800 秒 |
| last_fetch_at | datetime | 否 | null | 最近拉取时间 |
| last_error_code | string(64) | 否 | null | 最近错误代码 |
| last_error_key | string(128) | 否 | null | 最近错误翻译 key |
| last_error_params | json/text | 否 | null | 最近错误翻译参数，必须脱敏 |
| last_error_message | text | 否 | null | 最近错误内部摘要，必须脱敏，不作为前端展示文案 |
| created_at | datetime | 是 | now | 创建时间 |
| updated_at | datetime | 是 | now | 更新时间 |

约束与索引：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| PK | id | 主键 |
| FK | user_id -> users.id | 用户归属 |

说明：当前实现未在数据库层建立 `(user_id, name)` 唯一约束或 `source_url_hash` 索引，应用层也未做同用户下订阅名重名校验，允许重名。

实现规则：

- API 响应不得返回 `source_url_encrypted`。
- 列表和详情不得返回完整原始订阅 URL。
- 编辑时订阅 URL 不回显完整值，若用户要修改 URL 必须重新提交。
- 删除前检查 `conversion_sources.source_subscription_id` 是否引用。第一版可允许删除，但需要让关联输出订阅后续刷新失败并给出明确提示；也可在实现中改为禁止删除被引用的原始订阅。

## 3.4 conversions

输出订阅 / 转换记录表。保存生成订阅链接所需的配置和最近一次成功输出内容。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| id | string(32) | 是 | - | 主键 |
| user_id | string(32) | 是 | - | 所属用户 |
| name | string(128) | 是 | - | 输出订阅名称 |
| rule_id | string(32) | 否 | null | 使用的数据库规则，为空时查询数据库系统默认规则；查不到或无效则生成失败 |
| auto_rename_nodes | boolean | 是 | false | 是否启用 `订阅名-节点名称` |
| output_format | string(32) | 是 | `clash_meta` | `clash` / `clash_meta` / `sing_box` |
| token_hash | string(64) | 是 | - | token hash，用于校验 |
| token_plain | string(255) | 是 | - | 明文 token，用于复制完整订阅链接 |
| token_display | string(64) | 是 | - | 脱敏 token 展示 |
| token_expires_at | datetime | 否 | null | token 过期时间，null 表示永不过期 |
| node_count | integer | 否 | null | 最近成功生成节点数，创建时为 null，首次成功刷新后写入 |
| last_yaml | mediumtext/text | 否 | null | 最近一次成功生成的 YAML 或 JSON（历史字段名） |
| last_definition_hash | string(64) | 否 | null | 最近成功生成时“输出格式 + 规则内容 + 模板内容”的 SHA-256；只有与当前定义哈希一致时，`last_yaml` 才可用于源站故障回退 |
| last_node_names | json/text | 否 | null | 最近节点名摘要 |
| last_success_at | datetime | 否 | null | 最近成功刷新时间 |
| last_refresh_at | datetime | 否 | null | 最近刷新尝试时间 |
| last_error_code | string(64) | 否 | null | 最近错误代码 |
| last_error_key | string(128) | 否 | null | 最近错误翻译 key |
| last_error_params | json/text | 否 | null | 最近错误翻译参数，必须脱敏（当前实现中该字段暂未被写入） |
| last_error_message | text | 否 | null | 最近错误内部摘要，必须脱敏，不作为前端展示文案 |
| token_rotated_at | datetime | 否 | null | 最近 token 重置时间 |
| status | string(20) | 是 | `active` | `active` / `deleted` / `disabled` |
| created_at | datetime | 是 | now | 创建时间 |
| updated_at | datetime | 是 | now | 更新时间 |

约束与索引：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| PK | id | 主键 |
| FK | user_id -> users.id | 用户归属 |
| FK | rule_id -> subscription_rules.id | 使用规则 |
| UNIQUE | token_hash | token 唯一 |

说明：当前实现未对 `(user_id, status)`、`(token_hash, status)`、`token_expires_at`、`last_success_at` 建立数据库索引。

实现规则：

- `token_plain` 按用户要求明文保存，不加密。
- 普通列表和详情响应只返回 `token_display` 和脱敏订阅链接。
- 创建、重置 token、复制订阅链接接口可以返回完整订阅链接。
- `/sub/{token}` 查询时使用请求 token 的 hash 匹配 `token_hash`。
- 删除输出订阅后，`status` 设置为 `deleted`，旧订阅链接立即失效。

## 3.5 conversion_sources

输出订阅与原始订阅的关联表。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| id | string(32) | 是 | - | 主键 |
| conversion_id | string(32) | 是 | - | 输出订阅 ID |
| source_subscription_id | string(32) | 是 | - | 原始订阅 ID |
| sort_order | integer | 是 | 0 | 排序 |
| created_at | datetime | 是 | now | 创建时间 |

约束与索引：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| PK | id | 主键 |
| FK | conversion_id -> conversions.id | 输出订阅 |
| FK | source_subscription_id -> source_subscriptions.id | 原始订阅 |

说明：当前实现未在数据库层建立 `(conversion_id, source_subscription_id)` 唯一约束，应用层创建/编辑时也未做重复选择去重校验；`source_subscription_id`、`(conversion_id, sort_order)` 也未建立索引。

实现规则：

- 创建或编辑输出订阅时重建该表的关联关系。
- 后端必须校验所有 source 均属于当前用户。

## 3.6 user_settings

用户设置表。当前只有管理员账户时也按用户维度保存。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| id | string(32) | 是 | - | 主键 |
| user_id | string(32) | 是 | - | 所属用户 |
| locale | string(20) | 否 | null | 用户界面语言，例如 `zh-CN` |
| default_rule_id | string(32) | 否 | null | 默认订阅规则 |
| default_auto_rename_nodes | boolean | 是 | false | 新建输出订阅默认自动重命名 |
| filter_keywords | json/text | 是 | `[]` | 排除关键词 |
| keep_keywords | json/text | 是 | `[]` | 保留关键词 |
| rename_rules | json/text | 是 | `[]` | 节点重命名规则 |
| remove_emoji | boolean | 是 | true | 移除 emoji |
| remove_multiplier | boolean | 是 | true | 移除倍率信息 |
| remove_info_nodes | boolean | 是 | true | 移除套餐、流量、到期提示节点 |
| created_at | datetime | 是 | now | 创建时间 |
| updated_at | datetime | 是 | now | 更新时间 |

约束与索引：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| PK | id | 主键 |
| FK | user_id -> users.id | 用户归属 |
| FK | default_rule_id -> subscription_rules.id | 默认规则 |
| UNIQUE | user_id | 每个用户一条设置 |

`rename_rules` 建议结构：

```json
[
  {
    "pattern": "Hong Kong *",
    "replacement": "香港 *",
    "type": "wildcard"
  }
]
```

## 3.7 system_configs

系统配置表。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| key | string(128) | 是 | - | 主键 |
| value | json/text | 是 | - | 配置值 |
| updated_at | datetime | 是 | now | 更新时间 |

建议配置项：

| key | 说明 |
| --- | --- |
| `site_name` | 网站名 |
| `site_subtitle` | 网站副标题说明 |
| `site_url` | 网站对外访问地址；为空时使用当前请求的 `http(s)://host` |
| `system_output_template_clash` | Clash 基础 YAML 输出模板 |
| `system_output_template_clash_meta` | Clash Meta / Mihomo 基础 YAML 输出模板 |
| `system_output_template_sing_box` | Sing-Box 基础 JSON 输出模板 |
| `default_locale` | 系统默认界面语言 |
| `supported_locales` | 系统支持语言列表 |
| `output_cache_ttl_seconds` | 输出订阅缓存时间（秒），范围 0–86400；0 表示禁用 |
| `request_timeout_seconds` | 请求超时时间 |
| `max_subscription_size_mb` | 最大订阅响应大小 |
| `max_node_count` | 单次最大节点数量 |
| `fallback_to_last_success` | 刷新失败是否回退 |
| `allow_yaml_preview` | 是否允许用户预览 YAML |
| `allow_yaml_download` | 是否允许用户下载 YAML |
| `default_token_days` | 默认 token 有效期 |
| `max_token_days` | token 最大有效期 |

说明：系统默认订阅规则不保存在 `system_configs` 表中，而是作为 `subscription_rules` 表的一条记录（`is_system=true`、`is_default=true`、`user_id=null`）。这条规则和三条 `system_output_template_*` 记录分别是规则与模板的运行时唯一来源；缺失或内容无效时生成失败。

## 3.8 conversion_logs

转换日志表，用于用户查看错误记录和管理员排查。

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| id | string(32) | 是 | - | 主键 |
| conversion_id | string(32) | 是 | - | 输出订阅 ID |
| user_id | string(32) | 否 | null | 所属用户，用户被删除时置空（`ON DELETE SET NULL`） |
| action | string(32) | 是 | - | `create` / `refresh` / `manual_refresh` / `token_pull` |
| success | boolean | 是 | true | 是否成功，调用方写日志时均显式传入该值 |
| error_code | string(64) | 否 | null | 错误代码 |
| error_key | string(128) | 否 | null | 错误翻译 key（当前实现中该字段暂未被写入） |
| error_params | json/text | 否 | null | 错误翻译参数，必须脱敏（当前实现中该字段暂未被写入） |
| error_message | text | 否 | null | 脱敏内部摘要，不作为前端展示文案 |
| node_count | integer | 否 | null | 节点数量 |
| created_at | datetime | 是 | now | 创建时间 |

约束与索引：

| 类型 | 字段 | 说明 |
| --- | --- | --- |
| PK | id | 主键 |
| FK | conversion_id -> conversions.id | 输出订阅 |
| FK | user_id -> users.id（`ON DELETE SET NULL`） | 用户归属 |

说明：当前实现未对 `(conversion_id, created_at)`、`(user_id, created_at)`、`(success, error_code)` 建立数据库索引。

## 4. 关系说明

```mermaid
erDiagram
  users ||--o{ source_subscriptions : owns
  users ||--o{ subscription_rules : owns
  users ||--|| user_settings : has
  users ||--o{ conversions : owns
  users ||--o{ conversion_logs : owns
  subscription_rules ||--o{ conversions : used_by
  conversions ||--o{ conversion_sources : has
  source_subscriptions ||--o{ conversion_sources : selected_by
  conversions ||--o{ conversion_logs : logs
```

## 5. 删除与引用规则

| 操作 | 数据库处理 |
| --- | --- |
| 删除用户 | 第一版不提供 |
| 删除系统规则 | 管理端默认不提供物理删除 |
| 删除用户规则 | 若被转换记录引用则禁止删除 |
| 删除原始订阅 | 可删除，但关联输出订阅后续刷新会失败；实现时也可选择禁止删除被引用记录 |
| 删除输出订阅 | `conversions.status=deleted`，订阅 token 立即失效 |
| 重置 token | 更新 `token_hash`、`token_plain`、`token_display`、`token_rotated_at` |

## 6. SQLite / MySQL 兼容注意事项

| 项目 | SQLite | MySQL |
| --- | --- | --- |
| boolean | integer 0/1 | tinyint(1) |
| JSON | TEXT | JSON/TEXT（当前实现统一使用通用 `Text` 或 `TypeDecorator`，未使用 MySQL `JSON` 类型） |
| 最近成功输出 | TEXT | TEXT（当前实现未使用 `MEDIUMTEXT`，MySQL 下 `last_yaml` 受通用 TEXT 约 64KB 上限约束） |
| 外键 | 未显式启用 `PRAGMA foreign_keys=ON` | 默认支持 |
| 时间精度 | DateTime | DATETIME |

实现建议：

- 不依赖数据库特定 JSON 查询能力。
- 不使用 MySQL 专属字段类型作为业务前提。
- 若后续要依赖外键约束保护数据一致性，需在 SQLite 连接时显式启用 `PRAGMA foreign_keys=ON`（当前实现尚未启用）；生产环境使用大体积 YAML/JSON 输出时，建议评估是否需要将相关字段迁移为 MySQL `MEDIUMTEXT`。

## 7. 初始化数据

系统初始化由管理员在部署时通过命令行 `uv run flask --app run init-admin` 完成，写入：

1. 管理员用户。
2. 系统默认订阅规则。
3. 系统输出模板。
4. 系统配置默认值。
5. 管理员用户设置。

命令交互式提示管理员用户名与密码，也可用 `--username` / `--password` 选项非交互式传入。若数据库中已有可用的管理员账户，命令报错退出，不执行重复初始化。

规则和模板的初始内容来自 `backend/app/seeds/`。种子只在初始化阶段校验并复制到上述数据库记录，运行时不读取。旧数据库可显式运行 `uv run flask --app run install-missing-seeds`，该命令只补齐缺失的系统规则/模板记录，不覆盖现有记录；应用启动不会自动修复。

## 8. 敏感字段清单

| 表 | 字段 | 处理要求 |
| --- | --- | --- |
| users | password_hash | 不返回前端 |
| source_subscriptions | source_url_encrypted | 不返回前端，不写日志 |
| source_subscriptions | source_url_hash | 可用于内部排查，前端谨慎展示 |
| source_subscriptions | user_agent | 前端截断展示，日志脱敏 |
| source_subscriptions | last_error_params | 不得包含完整 URL、完整 token 或敏感 query |
| conversions | token_plain | 仅复制接口、创建和重置流程可使用 |
| conversions | token_hash | 不返回前端 |
| conversions | last_yaml | 仅预览、下载和 `/sub/{token}` 返回 |
| conversions | last_error_params | 不得包含完整 URL、完整 token 或敏感 query |
| conversion_logs | error_params | 不得包含完整 URL、完整 token 或敏感 query |

## 9. 建表与 schema 升级方式

当前版本未使用 Alembic 做正式的数据库迁移（`backend/migrations/` 下只有 `env.py` 脚手架，没有 `versions/` 目录和迁移版本文件；`pyproject.toml` 中声明了 `alembic` 依赖，但项目尚未实际驱动它）。

实际机制：

1. 应用启动时，`extensions.init_db()` 调用 `Base.metadata.create_all()`，按 SQLAlchemy 模型一次性创建全部缺失的表，无需手动指定建表顺序（外键关系由 SQLAlchemy 自动处理）。
2. 随后调用内部函数 `_apply_schema_updates()`，通过 `inspector.get_columns()` 检测个别历史新增字段（如 `conversions.output_format`、`conversions.last_definition_hash`、`source_subscriptions.node_cache_ttl_seconds`）是否已存在，缺失则执行幂等的 `ALTER TABLE ... ADD COLUMN`，用于兼容从旧版本升级、尚未包含该字段的既有数据库。
3. 执行 `uv run flask --app run init-admin` 写入初始化数据：管理员用户、系统默认订阅规则、系统输出模板（Clash / Clash Meta / Sing-Box 三份）、系统配置默认值。

后续若引入正式的 Alembic 迁移流程，需要先补齐 `alembic.ini` 与 `versions/` 目录，并将 `_apply_schema_updates()` 中的手工补丁迁移为标准迁移脚本。
