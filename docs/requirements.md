# UniSub 需求文档

## 1. 项目概述

UniSub 是一个个人部署的 Web 订阅转换工具，用于统一管理多个原始机场订阅，并将这些订阅中的节点连接信息合并转换为 OpenClash / Clash / Clash Meta / Mihomo / Sing-box 等客户端可用的订阅配置。

系统所有功能均需要登录后使用。用户登录后可以维护自己的原始机场订阅，创建新的输出订阅，选择一个或多个原始订阅进行合并，维护仅对自己生效的订阅规则，并生成带用户专属 token 的订阅链接。客户端拉取订阅时，需要通过该 token 校验权限。

当前版本默认只允许一个管理员账户。管理员账户在系统初始化时创建。系统设计需要预留多用户能力，便于后续扩展为多个用户分别登录、分别维护订阅和规则。

本项目不包含支付系统、套餐系统、邀请系统或商业化能力。

## 2. 项目目标

- 将机场订阅转换为 OpenClash / Clash / Clash Meta / Mihomo / Sing-box 等客户端可用配置。
- 支持用户统一保存和管理多个原始机场订阅。
- 支持为每个原始机场订阅配置独立订阅名。
- 支持为每个原始机场订阅配置拉取时使用的自定义 User Agent，默认为 `None`。
- 支持解析 Clash、Clash Meta、Mihomo、Sing-box、Base64 协议列表等不同格式的原始订阅。
- 系统只从原始订阅中提取节点连接信息，不使用原始订阅中的分流规则、策略组、DNS 或其他规则配置。
- 支持用户创建新的输出订阅，并选择多个原始订阅合并生成。
- 支持合并多个原始订阅时自动重命名节点，格式为 `订阅名-节点名称`。
- 未启用自动重命名时，尽量保留原始节点名称，仅在节点名称冲突时自动处理冲突，确保最终节点名称唯一。
- 支持登录后使用所有功能。
- 项目提供一套外部种子规则，并在系统初始化时写入数据库。
- 支持每个用户创建、编辑自己的订阅规则。
- 用户规则仅对当前用户自己的订阅转换生效。
- 生成后的订阅链接使用用户专属 token 校验权限。
- token 支持更改、过期和失效。
- 当前版本默认只允许一个管理员账户。
- 管理员账户在系统初始化时创建。
- 数据模型和权限模型预留多用户扩展能力。
- 支持订阅自动刷新，保证节点变更后客户端可以获取最新配置。
- 支持多语言界面与错误提示。
- 支持必要的安全防护，包括原订阅 URL 加密存储和 SSRF 防护。

## 3. 用户与权限

### 3.1 登录用户

当前版本系统默认只有一个管理员账户，因此管理员同时也是实际使用者。

登录用户可以：

- 新增、编辑、删除自己的原始机场订阅。
- 为每个原始机场订阅设置订阅名。
- 为每个原始机场订阅设置拉取用 User Agent，默认 `None`。
- 创建输出订阅。
- 选择一个或多个原始机场订阅进行合并。
- 设置输出订阅是否自动重命名节点。
- 获取客户端订阅链接。
- 复制订阅链接。
- 下载生成后的 YAML 文件。
- 预览生成后的 YAML 内容。
- 查看节点数量和部分节点名称。
- 查看转换失败时的友好错误提示。
- 创建、编辑、删除自己的订阅规则。
- 选择某条规则用于订阅转换。
- 查看自己的转换记录。
- 重置自己的订阅 token。
- 设置订阅 token 过期时间。
- 设置自己的界面语言。

### 3.2 管理员

当前版本默认只允许一个管理员账户。管理员在系统初始化时创建。

管理员可以：

- 登录系统。
- 使用全部订阅转换功能。
- 管理自己的原始机场订阅。
- 管理系统默认订阅规则。
- 管理系统基础输出模板。
- 管理系统设置。
- 查看系统转换记录。
- 重置订阅 token。
- 删除系统内转换记录或输出订阅。
- 执行系统初始化后的基础配置。

### 3.3 后续多用户预留

虽然当前版本只允许一个管理员账户，但需要在设计上预留多用户能力。

预留要求：

- 用户表应支持多个用户。
- 订阅规则应归属于用户。
- 原始机场订阅应归属于用户。
- 转换记录应归属于用户。
- 订阅 token 应归属于用户。
- API 查询必须按当前登录用户做数据隔离。
- 系统默认规则可以作为新用户初始规则模板。
- 管理员角色与普通用户角色在权限模型上可区分。

当前版本可以通过系统配置限制只允许一个管理员账户登录和使用，不开放注册，不开放创建普通用户入口。

## 4. 范围说明

### 4.1 本期包含

- 登录页面。
- 系统初始化创建默认管理员账户。
- 登录后访问订阅转换页面。
- 登录后管理当前用户自己的原始机场订阅。
- 登录后管理当前用户自己的订阅规则。
- 系统初始化时从外部种子文件写入一套数据库默认规则。
- 当前用户可复制默认规则并编辑为自己的规则。
- 多个原始机场订阅的统一保存和管理。
- 原始机场订阅拉取。
- 自定义 User Agent 拉取原始订阅。
- Base64 协议列表解码。
- Clash / Clash Meta / Mihomo / Sing-box 等原始订阅格式解析。
- 仅提取节点连接信息，忽略原始订阅中的分流规则。
- 多个原始订阅合并生成。
- OpenClash / Clash / Clash Meta / Mihomo YAML 生成。
- 规则文档驱动的动态策略组。
- 用户自定义分流规则。
- 系统输出模板。
- 节点过滤和重命名。
- 多订阅合并时按订阅名自动重命名节点。
- 节点名称冲突处理。
- 订阅自动刷新。
- 原订阅 URL 加密存储。
- SSRF 防护。
- 转换错误诊断。
- YAML 预览和下载。
- 配置保存前校验。
- 当前用户转换记录。
- 用户专属 token 校验。
- token 可重置。
- token 可设置过期时间。
- 多用户数据模型预留。

### 4.2 本期不包含

- 公开免登录转换。
- 用户自助注册。
- 支付系统。
- 套餐系统。
- 邀请系统。
- 多租户商业化管理。
- 普通访问密码。
- 多管理员管理界面。

## 5. 认证与初始化需求

### 5.1 系统初始化

系统首次启动时需要完成初始化。

初始化内容：

- 创建默认管理员账户。
- 写入系统默认订阅规则。
- 写入系统默认输出模板。
- 写入系统默认设置。

系统规则和三种输出模板的初始内容保存在 `backend/app/seeds/`。初始化命令必须先校验种子，再将其复制到数据库；种子文件不属于运行时配置来源。应用启动不得自动补写、修复或覆盖数据库规则与模板。旧部署缺少相关记录时，只能由管理员显式执行 `uv run flask --app run install-missing-seeds` 补装缺失记录。

初始化由管理员在部署服务器时通过命令行完成，不在前端页面进行：

- 管理员在后端目录执行 `uv run flask --app run init-admin`。
- 命令交互式提示输入管理员用户名（3–32 字符，仅字母数字下划线）与密码（≥ 8 字符，需确认）。
- 也可通过 `--username` / `--password` 选项非交互式传入，便于在容器或自动化脚本中部署。
- 可用 `uv run flask --app run setup-status` 查看当前初始化状态。

如果数据库中已经存在可用的管理员账户，命令报错退出，不再重复创建。前端首次加载时调用 `GET /api/setup/status`，未初始化时跳转登录页并提示需由管理员通过命令行完成初始化。

### 5.2 登录认证

系统所有页面和 API，除登录、健康检查、初始化状态查询和 OpenClash 订阅拉取接口外，均需要登录。

认证要求：

- 登录成功后写入 HttpOnly Cookie。
- Cookie 设置 `SameSite=Lax`。
- 生产环境启用 Secure Cookie。
- Session 需要设置过期时间。
- 后端 API 必须校验登录状态。
- 不应将登录 token 存储在 localStorage。
- 密码必须以 hash 形式存储，不允许明文存储。

### 5.3 订阅 token 权限校验

OpenClash / Mihomo 等客户端拉取订阅时通常无法携带浏览器登录态，因此订阅链接需要包含用户专属 token。

示例：

```text
https://example.com/sub/{token}
```

token 要求：

- token 归属于用户。
- token 归属于某条转换记录或某个用户订阅配置。
- token 应不可预测。
- token 支持手动重置。
- token 支持设置过期时间。
- token 过期后不能继续拉取订阅。
- token 重置后旧 token 立即失效。
- token 校验通过后才能返回 YAML。
- token 校验失败时不能泄露订阅是否存在、用户信息或原始订阅 URL。

## 6. 用户订阅规则需求

### 6.1 系统默认规则

系统初始化时从外部种子文件向数据库写入一套系统默认规则。

默认规则用于：

- 系统初始化后的开箱即用。
- 新用户的初始规则模板。
- 当前用户未创建自定义规则时的默认转换规则。

默认规则可包含：

- 常用分流规则。
- 默认策略组。
- 常用 rule-providers，可选。

端口、DNS、日志等客户端运行参数属于数据库中的系统输出模板，不属于订阅规则。

### 6.2 用户自定义规则

每个用户可以创建、编辑、删除不同的订阅规则。

要求：

- 规则必须归属于用户。
- 用户只能查看和编辑自己的规则。
- 用户规则仅对当前用户自己的转换记录生效。
- 用户可以选择某条规则作为默认规则。
- 用户可以在创建转换时选择使用哪条规则。
- 用户可以从系统默认规则复制一份再编辑。
- 删除规则前需要检查是否正在被转换记录使用。
- 正在被转换记录使用的用户规则默认禁止删除，用户需要先将相关输出订阅迁移到其他规则后才能删除。
- 删除规则失败时应返回正在使用该规则的输出订阅数量和可展示的输出订阅名称，便于用户定位和迁移。

### 6.3 规则内容

规则内容可以包含 Clash / Mihomo 规则片段。

示例：

```yaml
rules:
  - DOMAIN-SUFFIX,google.com,节点选择
  - DOMAIN-SUFFIX,youtube.com,节点选择
  - DOMAIN-SUFFIX,openai.com,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

保存要求：

- 保存前进行规则校验。
- 校验失败时不保存。
- 返回具体错误原因。
- 支持规则预览。

## 7. 订阅转换功能需求

### 7.1 原始机场订阅管理

登录用户需要先维护自己的原始机场订阅。原始机场订阅由系统统一保存和管理，后续创建输出订阅时可以从已保存的原始订阅中选择一个或多个进行合并。

要求：

- 原始机场订阅必须归属于当前用户。
- 每个原始机场订阅必须设置订阅名。
- 订阅名用于页面展示、合并选择和自动重命名节点。
- 同一用户下的订阅名建议唯一，避免用户选择时混淆。
- 订阅 URL 必须是合法 URL。
- 仅允许 `http` 和 `https` 协议。
- 每个原始机场订阅可以设置自定义 User Agent。
- User Agent 默认为 `None`，表示后端使用默认请求头或不额外设置 User Agent。
- 前端需要提供基础格式校验。
- 后端必须再次进行完整校验。
- 系统需要加密保存原始订阅 URL，不在列表、日志或错误信息中展示完整 URL。

### 7.2 拉取订阅内容

后端根据用户保存的原始订阅 URL 拉取远程内容。

要求：

- 若原始订阅配置了自定义 User Agent，则拉取时使用该 User Agent。
- 若 User Agent 为 `None`，则不使用用户自定义 User Agent。
- 设置请求超时时间。
- 限制响应体最大大小。
- 限制重定向次数。
- 每次重定向后的 URL 都必须重新进行 SSRF 校验。
- 不在日志中记录完整订阅 URL、完整 token 或敏感查询参数。

### 7.3 原始订阅格式识别与节点提取

原始机场订阅可能使用多种格式。系统需要自动识别订阅格式，并只提取节点连接信息。

要求支持：

- Base64 编码的协议 URL 列表。
- 明文协议 URL 列表。
- Clash YAML。
- Clash Meta YAML。
- Mihomo YAML。
- Sing-box JSON。

Base64 协议列表需要兼容：

- 标准 Base64。
- URL-safe Base64。
- 缺失 padding 的 Base64。
- 带换行的订阅内容。

解码后内容示例：

```text
ss://...
vmess://...
vless://...
trojan://...
anytls://...
hysteria://...
hysteria2://...
tuic://...
mierus://...
```

Clash / Clash Meta / Mihomo 原始订阅中只读取 `proxies` 等节点字段。Sing-box 原始订阅中只读取 `outbounds` 中可转换为代理节点的连接字段。Clash / Mihomo YAML 来源中的 `ssr` 类型节点会被原样读取并透传到 Clash 系列输出（不做协议参数解析），Sing-box 解析和输出均不支持 `ssr`。

明确不使用的原始订阅内容：

- `rules`。
- `rule-providers`。
- `proxy-groups`。
- `dns`。
- `routing`。
- `route`。
- 其他分流、策略、DNS、入站或客户端本地运行配置。

UniSub 最终输出中的分流规则和策略组只能来自数据库中的系统默认规则或当前输出订阅选择的用户规则；基础模板只能来自数据库中目标平台对应的系统输出模板。运行时不得从 Python 常量、前端常量、种子文件或原始订阅补充任何规则、策略组、规则提供器或模板内容。

### 7.4 协议解析

支持：

- `ss://`
- `vmess://`
- `vless://`
- `trojan://`
- `anytls://`
- `hysteria://`
- `hysteria2://`
- `tuic://`
- `mierus://`

可扩展支持：

- `ssr://`
- `wireguard://`

协议解析后需要提取：

- 节点名称。
- 服务器地址。
- 端口。
- 加密方式。
- 密码或 UUID。
- TLS 配置。
- SNI。
- WebSocket / gRPC / HTTP / Reality、Flow、uTLS、ALPN 等传输和 TLS 参数。
- 其他 Clash / Mihomo 支持的协议参数。

输出平台兼容性：

- Clash Meta / Mihomo 支持上述全部协议。
- 官方 Sing-box 不支持 Mieru，且不支持 TUIC v4 token 节点；生成 Sing-box
  配置时必须过滤这些不兼容节点，不得生成无效配置。
- 传统 Clash 只输出其原生支持的协议。

### 7.5 多原始订阅合并

用户创建新的输出订阅时，可以选择一个或多个已保存的原始机场订阅进行合并。

要求：

- 至少选择一个原始机场订阅。
- 只能选择当前用户自己的原始机场订阅。
- 系统分别拉取和解析被选中的原始订阅。
- 每个原始订阅只贡献节点连接信息。
- 系统将所有成功解析的节点合并为一个节点列表。
- 若部分原始订阅拉取或解析失败，应返回明确错误；后续可配置是否允许部分成功。
- 输出订阅需要保存所选择的原始订阅 ID 列表，用于后续自动刷新。

节点名称处理：

- 当用户启用自动重命名节点时，所有合并节点统一使用 `订阅名-节点名称` 格式，例如 `订阅名A-节点1`、`订阅名B-节点2`。
- 自动重命名使用的是原始机场订阅的订阅名，不使用远程订阅内容中的名称字段。
- 当用户未启用自动重命名节点时，系统应尽量保留原始节点名称。
- 未启用自动重命名且发生节点名称冲突时，系统必须自动处理冲突，确保最终输出的所有节点名称唯一。
- 冲突处理可以追加订阅名、序号或短后缀，但应尽量少改动未冲突节点名称。
- 最终生成配置中的 `proxies`、`proxy-groups` 和 `rules` 引用必须使用冲突处理后的唯一节点名称。

### 7.6 生成多平台输出配置

用户创建输出订阅时必须选择目标平台：

- Clash：生成传统 Clash YAML，并过滤客户端不支持的节点类型。
- Clash Meta / Mihomo / OpenClash：生成支持 VLESS、Reality 等扩展的 YAML。
- Sing-Box：生成 JSON 配置，将节点、策略组和兼容的 Clash 分流规则转换为 Sing-Box 结构。

Clash 系列输出结构应至少包含：

```yaml
mixed-port: 7890
allow-lan: true
mode: rule
log-level: info
dns:
  enable: true
proxies: []
proxy-groups: []
rules: []
```

生成时应使用：

- 当前用户选择的规则文档（含策略组、规则提供器和分流规则）。
- 当前用户的节点过滤和重命名配置。
- 当前输出订阅的自动重命名节点配置。
- 目标平台对应的系统输出模板。

### 7.7 生成订阅链接

转换成功后，系统返回一个客户端可订阅链接。

示例：

```text
https://example.com/sub/{token}
```

要求：

- token 应不可预测。
- token 归属于当前用户。
- token 绑定当前输出订阅或转换记录。
- token 可被当前用户或管理员重置。
- token 可设置过期时间。
- 旧 token 重置后立即失效。

### 7.8 YAML 预览与下载

转换成功后，登录用户可以：

- 复制订阅链接。
- 预览 YAML 内容。
- 下载 YAML 文件。
- 查看节点数量。
- 查看部分节点名称。

预览和下载接口需要登录校验，并且只能访问当前用户自己的转换结果。

## 8. 订阅自动刷新

生成的订阅链接不是一次性静态文件。

当客户端请求：

```http
GET /sub/{token}
```

系统应先校验 token：

- token 存在。
- token 未过期。
- token 未被重置失效。
- token 对应的转换记录状态有效。

校验通过后，根据缓存策略处理：

- 输出订阅缓存启用且未过期时，直接返回缓存结果。
- 输出订阅缓存禁用、未命中或过期时，进入生成程序。
- 生成时先读取每个原始订阅独立的节点缓存，仅在节点缓存未命中时拉取并解析对应原始订阅。
- 重新转换时继续使用每个原始订阅各自保存的 User Agent 配置。
- 重新转换时继续只提取原始订阅中的节点连接信息，不使用原始订阅中的分流规则。
- 重新转换时继续应用输出订阅保存的原始订阅选择范围和自动重命名节点设置。
- 刷新成功时，更新缓存和刷新时间。
- 刷新失败且允许回退、且数据库规则与模板内容均未变化时，返回上一次成功生成的配置，并记录错误。
- 刷新失败且不允许回退时，返回错误。
- 数据库规则或模板缺失、禁用、语法错误、引用错误时，无论是否允许刷新回退，都必须直接生成失败，不得返回旧配置。
- 数据库规则或模板内容变化后，所有旧定义对应的输出缓存立即失效；上一次成功结果只有在定义内容哈希仍一致时才可用于源站故障回退。

后台应可配置 0–86400 秒的输出缓存有效期（0 表示禁用）和失败回退策略。每个原始订阅允许用户配置 600–604800 秒的节点缓存有效期，默认 86400 秒。

## 9. 节点过滤与重命名

系统支持在转换时清洗节点。

### 9.1 节点过滤

可配置排除关键词，例如：

```text
官网
流量
剩余
套餐
到期
过期
重置
倍率
更新
```

支持保留关键词，用于只保留匹配特定地区或特定线路的节点。

当同一节点名称同时命中排除关键词和保留关键词时，保留关键词优先，即该节点应被保留。

节点过滤配置应支持按用户保存。当前版本只有一个管理员账户时，也应按用户维度存储，便于后续多用户扩展。

### 9.2 节点重命名

支持配置用户级节点重命名规则，也支持输出订阅级自动重命名节点。

示例：

```text
🇭🇰 香港 01 x1.5 => 香港 01
Hong Kong 01 => 香港 01
JP Tokyo 02 => 日本 02
```

可选清洗项：

- 移除 emoji。
- 移除倍率信息。
- 移除多余空格。
- 统一地区名称。

节点重命名配置应支持按用户保存。

多原始订阅合并时的自动重命名要求：

- 自动重命名是输出订阅级配置，由用户在创建或编辑输出订阅时选择。
- 启用后，节点名称统一生成为 `订阅名-节点名称`。
- 订阅名来自系统中保存的原始机场订阅名称。
- 自动重命名应在节点清洗后、最终冲突检查前执行。
- 即使启用自动重命名，系统仍需做最终唯一性检查，避免同一原始订阅内部存在同名节点。
- 未启用自动重命名时，系统只处理实际冲突的节点名称，未冲突节点名称保持原样。

## 10. 种子规则中的默认策略组

系统不得在生成器中自动创建任何策略组。首次初始化使用的种子规则可以预置常用策略组；初始化完成后，它们与其他规则一样只从数据库读取，管理员可以修改或删除。

种子规则建议包含：

- 节点选择。
- 自动选择。
- 故障转移。
- 香港节点。
- 日本节点。
- 美国节点。
- 新加坡节点。
- 台湾节点。
- DIRECT。
- REJECT。

地区策略组的筛选表达式也必须写在种子规则或数据库规则的 `filter` 字段中，不得固化在节点处理代码中。可参考：

```text
香港节点：HK / Hong Kong / 香港 / 港
日本节点：JP / Japan / Tokyo / Osaka / 日本 / 日
美国节点：US / United States / America / Los Angeles / 美国 / 美
新加坡节点：SG / Singapore / 新加坡 / 狮城
台湾节点：TW / Taiwan / 台湾 / 台
```

策略组示例：

```yaml
proxy-groups:
  - name: 节点选择
    type: select
    proxies:
      - 自动选择
      - 故障转移
      - DIRECT

  - name: 自动选择
    type: url-test
    url: https://www.gstatic.com/generate_204
    interval: 300
    proxies: []

  - name: 故障转移
    type: fallback
    url: https://www.gstatic.com/generate_204
    interval: 300
    proxies: []
```

实际生成时，只对数据库规则中的 `include-all-proxies` 等声明展开真实节点；生成器不得添加规则文档未声明的组。

## 11. 管理与设置需求

### 11.1 系统模板管理

管理员可以分别编辑 Clash、Clash Meta 和 Sing-Box 的基础输出模板，各平台模板独立保存。

模板可包含：

- `mixed-port`
- `allow-lan`
- `mode`
- `log-level`
- `dns`

策略组、规则提供器和分流规则统一属于订阅规则文档，不再放入系统输出模板。

要求：

- Clash / Clash Meta 模板保存前校验 YAML 语法。
- Sing-Box 模板保存前校验 JSON 语法。
- 校验策略组引用关系。
- 支持使用示例节点生成对应平台的配置预览。
- 运行时必须按目标平台从数据库读取并校验模板；记录缺失、为空或格式错误时直接生成失败。
- 种子模板只允许在初始化或显式补装命令中读取，不得作为运行时回退。

### 11.2 系统设置

后台应支持配置：

- 网站对外访问地址（含 `http://` 或 `https://` 的域名/IP，可带端口）；设置后统一用于生成订阅链接等外部地址，未设置时使用当前请求的 `http(s)://host`。
- 缓存有效期。
- 请求超时时间。
- 最大订阅大小。
- 单次最大节点数量。
- 刷新失败是否返回上一次成功配置。
- 是否允许用户预览 YAML。
- 是否允许用户下载 YAML。
- 默认 token 有效期。
- token 最大有效期。
- 默认界面语言。
- 支持的界面语言列表。

### 11.3 用户设置

用户维度设置应支持：

- 界面语言。
- 默认订阅规则。
- 节点过滤关键词。
- 节点保留关键词。
- 节点重命名规则。
- 是否移除 emoji。
- 是否移除倍率信息。
- 是否移除套餐、流量、到期提示节点。
- 创建输出订阅时是否默认启用自动重命名节点。

当前版本只有一个管理员账户时，也应使用用户维度配置存储这些设置。

## 12. 转换记录与 token 管理

### 12.1 转换记录

登录用户可以查看自己的转换记录。

记录字段包括：

- 转换 ID。
- 所属用户。
- 输出订阅名称。
- 已选择的原始订阅列表。
- 是否启用自动重命名节点。
- 当前 token hash 或脱敏 token。
- token 过期时间。
- 原始订阅 URL hash 列表或关联原始订阅记录。
- 使用的规则 ID。
- 节点数量。
- 最近成功刷新时间。
- 最近刷新时间。
- 最近错误代码。
- 最近错误信息。
- token 重置时间。
- 创建时间。
- 更新时间。

要求：

- 用户只能查看自己的转换记录。
- 不展示完整原订阅 URL。
- 不展示加密后的原订阅密文。
- 不展示完整 token。
- 转换详情页可以展示脱敏后的订阅链接，并提供复制完整订阅链接的操作；复制操作可以写入完整链接到剪贴板，但页面文本不得直接明文展示完整 token。
- 错误信息不能泄露敏感订阅参数。

### 12.2 重置订阅 token

用户可以对自己的转换记录重置 token。管理员可以重置系统内转换记录的 token。

要求：

- 旧 token 立即失效。
- 新 token 可继续使用原订阅 URL 自动刷新。
- 新 token 可设置过期时间。
- 记录 token 重置时间。

### 12.3 token 过期

token 支持过期时间。

要求：

- token 过期后 `/sub/{token}` 不能返回 YAML。
- 用户可以在允许范围内修改 token 过期时间。
- 系统可以提供默认 token 有效期。
- 管理员可以设置 token 最大有效期。

## 13. 多语言需求

系统需要支持多语言界面与多语言错误提示。

### 13.1 语言范围

要求：

- 系统默认语言为 `zh-CN`。
- 系统应支持配置可用语言列表。
- 前端所有系统内置文案、菜单、按钮、Toast、表单校验提示、错误提示均应通过 i18n 资源渲染。
- 用户自定义内容不翻译，例如订阅名、规则名、节点名、用户填写的重命名规则。
- YAML 输出内容不做界面语言翻译，仍按 Clash / Mihomo 配置语义生成。
- 客户端订阅拉取接口 `/sub/{token}` 不需要返回多语言页面内容。

### 13.2 语言选择

语言来源优先级：

1. 用户设置中的界面语言。
2. 登录前本地保存的语言选择。
3. 浏览器 `Accept-Language`。
4. 系统默认语言。

要求：

- 登录页也需要支持语言切换。
- 登录后用户可以在用户设置中保存界面语言。
- 管理员可以配置系统默认语言和可用语言列表。
- 若用户选择的语言不再可用，前端回退到系统默认语言。

### 13.3 API 错误国际化

API 不应把中文错误文案作为接口合同。

错误响应应返回：

- 稳定错误代码 `code`。
- 稳定翻译 key，例如 `messageKey`。
- 可插值参数 `messageParams`。

示例：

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

前端根据当前语言将 `messageKey` 渲染为对应语言文案。

规则校验、模板校验等包含行列信息的错误，也应返回 `messageKey` 和 `messageParams`，由前端拼接本地化提示。

### 13.4 后端日志与历史错误

要求：

- 转换记录、原始订阅最近错误、转换日志应保存错误代码和错误翻译 key。
- 可保存脱敏后的内部错误摘要用于排查，但该摘要不作为前端展示文案。
- 错误上下文参数不得包含完整订阅 URL、完整 token 或敏感 query。

## 14. 安全需求

### 14.1 原订阅 URL 加密存储

为了支持订阅自动刷新，系统需要保存用户维护的原始机场订阅 URL，但不能明文存储。

要求：

- 数据库中加密保存每个原始机场订阅 URL。
- 使用服务端环境变量作为加密密钥。
- 日志不输出完整订阅 URL。
- 后台和列表页只显示 URL hash 或脱敏信息。
- 自定义 User Agent 不应包含敏感 token；若用户填写了敏感内容，日志和错误信息也不得完整输出。

建议环境变量：

```env
SUBSCRIPTION_ENCRYPTION_KEY=your-random-secret
```

### 14.2 SSRF 防护

用户可提交任意订阅 URL，因此后端请求远程 URL 前必须进行 SSRF 防护。

要求：

- 只允许 `http` 和 `https` 协议。
- 请求前解析 DNS 并校验 IP。
- 跳转后的 URL 必须重新校验。
- 禁止访问内网、回环、本地链路和云服务器 metadata 地址。

必须禁止：

```text
localhost
127.0.0.0/8
10.0.0.0/8
172.16.0.0/12
192.168.0.0/16
169.254.0.0/16
::1
fc00::/7
fe80::/10
云服务器 metadata 地址
```

### 14.3 频率与资源限制

建议实现：

- 单用户转换频率限制。
- 单 IP 转换频率限制。
- 单 token 拉取频率限制。
- 单次请求超时限制。
- 单次响应体大小限制。
- 单次最大节点数量限制。
- 最大重定向次数限制。

### 14.4 敏感信息保护

要求：

- 不在日志中打印完整订阅 URL。
- 不在前端暴露原订阅 URL。
- 不在后台列表展示完整订阅 URL。
- 不展示完整 token。
- 错误信息中不得包含完整 token、完整订阅 URL 或敏感查询参数。

## 15. 错误诊断

转换失败时，系统需要返回明确错误代码、错误翻译 key 和安全的插值参数。前端根据当前语言渲染友好提示。

错误代码建议：

| 错误代码 | 说明 |
| --- | --- |
| `UNAUTHORIZED` | 用户未登录 |
| `FORBIDDEN` | 无权访问该资源 |
| `TOKEN_INVALID` | 订阅 token 无效 |
| `TOKEN_EXPIRED` | 订阅 token 已过期 |
| `INVALID_URL` | 订阅链接格式错误 |
| `BLOCKED_PRIVATE_HOST` | 目标地址属于内网或禁止访问地址 |
| `FETCH_TIMEOUT` | 拉取订阅超时 |
| `FETCH_FAILED` | 订阅链接无法访问 |
| `INVALID_BASE64` | 订阅内容不是合法 Base64 |
| `UNSUPPORTED_SUBSCRIPTION_FORMAT` | 原始订阅格式不支持 |
| `EMPTY_SUBSCRIPTION` | 订阅为空 |
| `NO_SOURCE_SUBSCRIPTION_SELECTED` | 未选择原始订阅 |
| `SOURCE_SUBSCRIPTION_NOT_FOUND` | 原始订阅不存在或无权访问 |
| `NODE_NAME_CONFLICT_UNRESOLVED` | 节点名称冲突无法自动处理 |
| `UNSUPPORTED_PROTOCOL` | 没有识别到支持协议 |
| `PARTIAL_PARSE_FAILED` | 部分节点解析失败 |
| `YAML_GENERATE_FAILED` | 生成 YAML 失败 |
| `CONFIG_VALIDATION_FAILED` | 规则或模板配置校验失败 |

用户前端通过错误翻译 key 显示友好错误提示。后台日志可以记录更详细上下文，但不能泄露完整订阅 URL 或完整 token。

## 16. 配置校验

用户保存订阅规则、管理员保存系统模板时，后端必须先校验。

校验内容：

- YAML 语法正确。
- `rules` 格式符合 Clash / Mihomo 规则。
- `proxy-groups` 引用的策略存在。
- `rules` 引用的策略组存在。
- 存在 `MATCH` 兜底规则。
- `proxy-groups` 中至少包含一个可用策略组。
- 内置 `DIRECT` / `REJECT` 处理正确。

校验失败时：

- 不保存配置。
- 返回具体错误位置或错误原因。
- 前端展示可理解的错误提示。

## 17. 接口需求

### 17.1 多语言接口

```http
GET /api/i18n/config
```

### 17.2 认证接口

```http
POST /api/auth/login
POST /api/auth/logout
GET /api/auth/me
```

### 17.3 初始化接口

```http
GET /api/setup/status
```

仅保留只读的初始化状态查询接口；系统初始化由管理员通过命令行 `uv run flask --app run init-admin` 完成，不提供初始化提交接口。

### 17.4 原始机场订阅接口

以下接口均需要登录。

```http
GET /api/source-subscriptions
POST /api/source-subscriptions
GET /api/source-subscriptions/{id}
PUT /api/source-subscriptions/{id}
DELETE /api/source-subscriptions/{id}
POST /api/source-subscriptions/{id}/refresh
```

创建或更新请求：

```json
{
  "name": "订阅名A",
  "url": "https://example.com/api/v1/client/subscribe?token=xxx",
  "userAgent": null,
  "nodeCacheTtlSeconds": 86400
}
```

说明：

- `name` 为用户自定义订阅名。
- `userAgent` 为 `null` 时表示 `None`，拉取时不使用用户自定义 User Agent。
- 响应和列表中不得返回完整原始订阅 URL。

### 17.5 订阅转换接口

以下接口均需要登录。

#### 创建转换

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

说明：字段名为 `sourceIds`（实际接口实现），并需指定 `outputFormat`（`clash` / `clash_meta` / `sing_box`）。

响应：

```json
{
  "success": true,
  "conversionId": "conv_123",
  "subscriptionUrl": "https://your-domain.com/sub/sub_token_xxx",
  "nodeCount": 20,
  "tokenExpiresAt": "2026-06-28T00:00:00.000Z"
}
```

#### 获取当前用户转换记录

```http
GET /api/conversions
GET /api/conversions/{id}
```

#### 预览 YAML

```http
GET /api/conversions/{id}/preview
```

#### 下载 YAML

```http
GET /api/conversions/{id}/download
```

#### 重置 token

```http
POST /api/conversions/{id}/rotate-token
```

#### 修改 token 过期时间

```http
PUT /api/conversions/{id}/token-expiration
```

### 17.6 订阅输出接口

该接口不依赖浏览器登录态，但必须校验订阅 token。

```http
GET /sub/{token}
```

响应：

```text
OpenClash / Clash / Clash Meta / Mihomo YAML 内容
```

### 17.7 用户规则接口

以下接口均需要登录，并且只能操作当前用户自己的规则。

```http
GET /api/rules
POST /api/rules
GET /api/rules/{id}
PUT /api/rules/{id}
DELETE /api/rules/{id}
POST /api/rules/{id}/validate
POST /api/rules/{id}/preview
POST /api/rules/copy-default
```

### 17.8 用户设置接口

```http
GET /api/user/settings
PUT /api/user/settings
```

用户设置响应和请求中应包含：

```json
{
  "locale": "zh-CN"
}
```

### 17.9 管理接口

当前版本只有默认管理员账户可以访问。

```http
GET /api/admin/system-rules
PUT /api/admin/system-rules
GET /api/admin/template
PUT /api/admin/template
GET /api/admin/settings
PUT /api/admin/settings
GET /api/admin/conversions
POST /api/admin/conversions/{id}/rotate-token
DELETE /api/admin/conversions/{id}
```

系统设置响应和请求中应包含：

```json
{
  "siteName": "UniSub",
  "siteSubtitle": "订阅转换工具",
  "defaultLocale": "zh-CN",
  "supportedLocales": ["zh-CN"]
}
```

## 18. 数据模型建议

### 18.1 users

```text
id
username
password_hash
role
status
created_at
updated_at
```

说明：

- 当前版本默认只有一个 `admin` 用户。
- `role` 预留 `admin` / `user`。
- `status` 预留启用、禁用等状态。

### 18.2 subscription_rules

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

说明：

- 系统默认规则可使用 `is_system=true`。
- 用户自定义规则应关联 `user_id`。
- 当前用户只能编辑自己的非系统规则。
- 系统默认规则可复制为用户规则。

### 18.3 source_subscriptions

```text
id
user_id
name
source_url_hash
source_url_encrypted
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

- 每条记录表示一个用户保存的原始机场订阅。
- `name` 是用户指定的订阅名，用于合并选择和自动重命名节点。
- `user_agent` 默认为 `null`，表示 `None`。
- `source_url_encrypted` 加密保存原始订阅 URL。
- 列表页和 API 响应不返回完整原始订阅 URL。
- `last_error_key` 用于前端多语言展示，`last_error_params` 保存安全的插值参数。
- `last_error_message` 仅作为脱敏后的内部排查摘要，不作为前端展示文案。
- 原始订阅只作为节点连接信息来源，不作为规则来源。

### 18.4 conversions

```text
id
user_id
name
rule_id
auto_rename_nodes
output_format
token_hash
token_plain
token_display
token_expires_at
node_count
last_yaml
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

- 第一版最终方案确认 token 同时保存 `token_hash`（用于校验）与 `token_plain`（明文，用于详情页后续再次复制完整订阅链接），无需额外加密；`token_display` 保存脱敏展示值。不得在列表、日志或普通页面文本中展示完整 token，仅复制、创建和重置流程可返回完整值。详见技术设计文档「已确认技术约束」。
- 创建或重置 token 时，可以向用户明文展示一次完整订阅链接；转换详情页后续只展示脱敏链接，但复制操作可以复制完整订阅链接。
- 查询列表时只能展示脱敏 token。
- 本输出订阅选择合并的原始订阅通过独立关联表（`conversion_sources`）保存，而不是本表内的 JSON 数组字段。
- `output_format` 表示目标输出平台，取值 `clash` / `clash_meta` / `sing_box`。
- `auto_rename_nodes` 表示该输出订阅是否启用 `订阅名-节点名称` 自动重命名。
- `last_error_key` 用于前端多语言展示，`last_error_params` 保存安全的插值参数。
- `last_error_message` 仅作为脱敏后的内部排查摘要，不作为前端展示文案。
- `status` 表示输出订阅状态（`active` / `deleted` / `disabled`）。

### 18.5 user_settings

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

### 18.6 system_configs

```text
key
value
updated_at
```

可用于保存：

- 网站名。
- 网站副标题说明。
- 系统输出模板。
- 系统设置。
- 默认界面语言。
- 支持的界面语言列表。
- 默认 token 有效期。
- token 最大有效期。
- 缓存策略。
- 请求限制。

### 18.7 conversion_logs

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

- `error_key` 用于前端多语言展示。
- `error_params` 保存安全的插值参数。
- `error_message` 仅作为脱敏后的内部排查摘要，不作为前端展示文案。

## 19. MVP 版本

第一版建议实现：

- 系统初始化创建默认管理员账户。
- 登录后使用系统。
- 当前版本只允许一个管理员账户。
- 数据结构预留多用户能力。
- 系统默认自带一套订阅规则。
- 当前用户可以复制、创建、编辑自己的订阅规则。
- 当前用户规则仅对自己生效。
- 支持多语言界面、语言切换和 API 错误 key 返回。
- 登录用户可以新增、编辑、删除多个原始机场订阅。
- 每个原始机场订阅支持订阅名和自定义 User Agent，User Agent 默认 `None`。
- 登录用户创建输出订阅时可以选择多个原始机场订阅合并。
- 拉取并解析 Base64 协议列表、Clash、Clash Meta、Mihomo、Sing-box 原始订阅。
- 只从原始订阅中提取节点连接信息，不使用原始订阅中的分流规则。
- 解析 `ss` / `vmess` / `vless` / `trojan`。
- 根据输出订阅选择生成 Clash、Clash Meta / Mihomo YAML 或 Sing-Box JSON。
- 规则文档驱动的动态策略组。
- 节点过滤和重命名。
- 多订阅合并时支持按 `订阅名-节点名称` 自动重命名。
- 未自动重命名时支持节点名称冲突处理。
- 订阅自动刷新。
- 加密保存原订阅 URL。
- SSRF 防护。
- 转换错误诊断。
- YAML 预览和下载。
- 用户专属 token 校验。
- token 可重置。
- token 可过期。
- 保存前配置校验。
- 查看当前用户转换记录。
