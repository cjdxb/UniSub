# UniSub

UniSub 是一个个人部署的 Web 订阅转换工具，用于统一管理多个原始机场订阅，并将其中的节点连接信息合并转换为 OpenClash / Clash / Clash Meta / Mihomo / Sing-box 等客户端可用的订阅配置。

系统所有功能均需登录后使用，当前版本默认只支持一个管理员账户，但数据模型和权限模型已预留多用户扩展能力。项目不包含支付、套餐或邀请等商业化功能。

## 功能特性

- **多原始订阅管理**：保存多个机场订阅，分别设置订阅名和自定义 User Agent。
- **多格式解析**：自动识别并解析 Base64 协议列表、明文协议 URL、Clash / Clash Meta / Mihomo YAML、Sing-box JSON 等原始订阅格式。
- **多协议支持**：`ss` / `vmess` / `vless` / `trojan` / `anytls` / `hysteria` / `hysteria2` / `tuic` / `mierus`，Clash 系列输出还支持 `ssr` 节点原样透传。
- **多订阅合并**：选择一个或多个原始订阅合并为一个输出订阅，支持按 `订阅名-节点名称` 自动重命名，未启用时自动处理节点名冲突。
- **多平台输出**：生成 Clash、Clash Meta / Mihomo / OpenClash 兼容 YAML，或 Sing-box JSON 配置，并自动过滤目标平台不支持的节点类型。
- **节点过滤与重命名**：支持排除关键词、保留关键词、去除 emoji、去除倍率信息等清洗规则。
- **动态策略组**：由订阅规则定义策略组，按实际引用裁剪，并支持按节点名动态筛选地区节点。
- **订阅规则管理**：初始化时将种子规则写入数据库，运行时完全由数据库规则驱动策略组、规则提供器和分流规则。
- **订阅自动刷新**：分级缓存机制，输出订阅缓存 + 每个原始订阅独立的节点缓存，支持刷新失败回退。
- **专属订阅 token**：`/sub/{token}` 免登录拉取，token 可重置、可设置过期时间。
- **安全防护**：原始订阅 URL 加密存储，请求前 SSRF 校验，日志与页面全程脱敏展示。
- **多语言界面**：前端文案与后端错误提示均支持 i18n。

## 技术栈

**后端**：Python + Flask + SQLAlchemy + Alembic + PyYAML + httpx + cryptography + Redis

**前端**：Vue 3 + Vite + TypeScript + Vue Router + Pinia + Axios

## 快速开始

### 环境要求

| 组件 | 版本 |
| --- | --- |
| uv | 最新稳定版 |
| Python | 3.11+（开发使用 3.12） |
| Node.js | 18+ |
| 数据库 | SQLite（默认）或 MySQL 5.7+/8.0 |
| Redis | 6.2+ |

### 后端

```bash
uv sync

cd backend
cp .env.example .env   # 按需修改，务必设置 SECRET_KEY 和 SUBSCRIPTION_ENCRYPTION_KEY

uv run flask --app run init-admin   # 交互式创建管理员账户
uv run python run.py                # 监听 0.0.0.0:5001
```

规则与输出模板的唯一运行时来源是数据库。`backend/app/seeds/` 只用于首次初始化，应用启动和配置生成不会读取种子作为回退。旧部署若缺少系统规则或模板，需要显式执行：

```bash
cd backend
uv run flask --app run install-missing-seeds
```

该命令只补充缺失记录，不覆盖数据库中的现有内容。数据库规则或目标平台模板缺失、禁用或校验失败时，本次生成直接失败；系统不会使用 Python 常量、种子文件或旧定义生成的缓存兜底。

`uv sync` 会根据根目录的 `pyproject.toml` 和 `uv.lock` 创建 `.venv` 并安装运行、开发依赖，无需手动激活虚拟环境。常用命令：

```bash
uv run pytest                         # 运行后端测试
uv add <package>                      # 添加运行依赖
uv add --dev <package>                # 添加开发依赖
uv lock --upgrade-package <package>   # 升级并重新锁定指定依赖
```

### 前端

```bash
cd frontend
npm install
npm run dev       # 开发模式
npm run build     # 生产构建，产物在 frontend/dist/
```

生产环境部署（含 systemd、Nginx 反向代理配置示例）详见 [`docs/deployment.md`](docs/deployment.md)。

## 项目结构

```text
pyproject.toml / uv.lock / .python-version
            Python 依赖声明、精确锁定版本与开发解释器版本
backend/    Flask 后端：API、订阅解析、YAML/JSON 生成、安全拉取等
frontend/   Vue 3 前端：管理界面
docs/       需求、技术方案、接口、数据库、交互与部署文档
```

## 文档

- [需求文档](docs/requirements.md)
- [技术方案](docs/technical-design.md)
- [接口设计](docs/api-design.md)
- [数据库设计](docs/database-design.md)
- [交互设计](docs/interaction-design.md)
- [订阅规则编写指南](docs/subscription-rule-guide.md)
- [部署说明](docs/deployment.md)

## 许可证

[GPL-3.0](LICENSE)
