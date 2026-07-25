# UniSub 部署说明

本文档描述在单台 Linux / macOS 服务器上部署 UniSub 的步骤。当前版本不涉及 Docker，采用「Python 运行后端 + 构建前端静态文件 + 反向代理」的方式。

UniSub 分为两部分：

- **后端**（`backend/`）：Flask 应用，提供 `/api/**` 管理接口与 `/sub/{token}` 订阅拉取接口。
- **前端**（`frontend/`）：Vue 3 + Vite，构建为静态文件，由 Web 服务器（如 Nginx）托管，并将 `/api`、`/sub` 反向代理到后端。

---

## 1. 环境要求

| 组件 | 版本 | 说明 |
| --- | --- | --- |
| Python | 3.11+（开发使用 3.12） | 运行后端 |
| Node.js | 18+ | 仅用于构建前端静态文件 |
| 数据库 | SQLite（默认）或 MySQL 5.7+/8.0 | 生产建议 MySQL |
| Redis | 6.2+ | 缓存生成后的订阅配置 |
| Web 服务器 | Nginx / Caddy 等 | 托管前端静态文件并反向代理后端 |

---

## 2. 后端部署

### 2.1 安装依赖

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> 若使用 MySQL，额外安装驱动：`pip install pymysql`。
> 若使用 gunicorn 作为生产 WSGI 服务器：`pip install gunicorn`（未列入 `requirements.txt`，按需安装）。

### 2.2 配置环境变量

复制示例文件并按生产环境修改：

```bash
cp .env.example .env
```

后端会固定读取 `backend/.env`，因此从项目根目录、`backend/` 目录或
systemd 启动时行为一致。系统已显式导出的同名环境变量优先级更高，不会被
`.env` 覆盖。管理员后台中的“系统设置”仍保存在数据库中，不属于此文件。

关键项：

| 变量 | 说明 |
| --- | --- |
| `FLASK_ENV` | 生产环境设为 `production`（启用安全 Cookie 等） |
| `FLASK_HOST` | 使用 Flask 内置服务器时的监听地址，默认 `0.0.0.0` |
| `FLASK_PORT` | 使用 Flask 内置服务器时的监听端口，默认 `5001` |
| `SECRET_KEY` | **必须修改**，用于 session 签名，设为足够长的随机字符串 |
| `DATABASE_URL` | SQLite：`sqlite:///unisub.db`；MySQL：`mysql+pymysql://user:password@host:3306/unisub` |
| `REDIS_URL` | Redis 连接地址，默认 `redis://localhost:6379/0`；生产环境应配置认证 |
| `REDIS_KEY_PREFIX` | Redis 键前缀，默认 `unisub`；多个实例共用 Redis 时应使用不同前缀 |
| `SUBSCRIPTION_ENCRYPTION_KEY` | **所有环境都必须在 `backend/.env` 中设置**，用于加密保存原始订阅 URL；缺失时拒绝执行相关加解密操作 |
| `SESSION_TYPE` | 默认 `cachelib`（进程内）。多进程 / 多 worker 部署需改为 `filesystem` 并共享 `SESSION_FILE_DIR`，否则登录态不共享 |
| `SESSION_TIMEOUT_SECONDS` | 登录会话有效期，默认 3600 秒 |
| `SESSION_FILE_DIR` | `SESSION_TYPE=filesystem` 时的共享会话目录 |

生成随机密钥：

```bash
# SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(48))"

# SUBSCRIPTION_ENCRYPTION_KEY
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### 2.3 准备数据库

应用启动时会自动创建所需数据表（`Base.metadata.create_all`），首次部署无需手动建表。使用 MySQL 时需先手动创建空数据库：

```sql
CREATE DATABASE unisub CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

> 当前版本通过启动时 `create_all()` 建表，随后由 `_apply_schema_updates()`（`backend/app/extensions.py`）对个别历史新增字段执行幂等的 `ALTER TABLE ... ADD COLUMN`，用于兼容从旧版本升级、尚未包含该字段的既有数据库。项目尚未启用 Alembic 做正式迁移：`migrations/` 目录下只有 `env.py` 一个脚手架文件，既没有 `alembic.ini` 配置，也没有 `versions/` 迁移版本目录（`requirements.txt` 中虽声明了 `alembic` 依赖，但当前并未被驱动使用）。后续若引入正式迁移，需要先补齐 `alembic.ini` 和 `versions/`。

### 2.4 初始化系统（创建管理员）

**系统初始化不在前端页面进行，由管理员在部署时通过命令行完成。** 在 `backend/` 目录、激活虚拟环境后执行：

```bash
flask --app run init-admin
```

命令会交互式提示：

- 管理员用户名：3–32 字符，仅字母、数字、下划线。
- 管理员密码：至少 8 个字符，需二次确认。

初始化会写入：默认管理员账户、系统默认订阅规则、系统输出模板、系统默认配置。

非交互式（适合自动化脚本，注意命令历史会记录明文密码）：

```bash
flask --app run init-admin --username admin --password 'your-strong-password'
```

查看初始化状态：

```bash
flask --app run setup-status
```

> 若数据库中已存在可用的管理员账户，命令会报错退出，不会重复创建。

### 2.5 启动后端

开发 / 简易场景（Flask 内置服务器，不建议用于高负载生产）：

```bash
python run.py        # 监听 0.0.0.0:5001
```

生产推荐使用 WSGI 服务器（以 gunicorn 为例）：

```bash
gunicorn --workers 1 --bind 127.0.0.1:5001 "run:app"
```

> **关于 worker 数量**：默认 `SESSION_TYPE=cachelib` 为进程内存储，多 worker 之间登录态不共享。若需多 worker，请将 `SESSION_TYPE` 改为 `filesystem` 并通过 `SESSION_FILE_DIR` 指向一个共享目录。

建议用 systemd 托管后端进程，示例 unit：

```ini
# /etc/systemd/system/unisub.service
[Unit]
Description=UniSub backend
After=network.target redis.service

[Service]
WorkingDirectory=/opt/unisub/backend
EnvironmentFile=/opt/unisub/backend/.env
ExecStart=/opt/unisub/backend/.venv/bin/gunicorn --workers 1 --bind 127.0.0.1:5001 run:app
Restart=on-failure
User=unisub

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now unisub
```

---

## 3. 前端部署

### 3.1 构建静态文件

```bash
cd frontend
npm install
npm run build        # 产物输出到 frontend/dist/
```

将 `frontend/dist/` 部署到 Web 服务器的站点目录（如 `/var/www/unisub`）。

### 3.2 Nginx 配置示例

前端为单页应用（SPA），需将未匹配的路由回退到 `index.html`，并把 `/api`、`/sub` 反向代理到后端：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /var/www/unisub;       # frontend/dist 的内容
    index index.html;

    # 前端 SPA 路由回退
    location / {
        try_files $uri $uri/ /index.html;
    }

    # 后端管理接口
    location /api/ {
        proxy_pass http://127.0.0.1:5001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 客户端订阅拉取接口
    location /sub/ {
        proxy_pass http://127.0.0.1:5001;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## 4. HTTPS 与安全

- 生产环境建议通过 Nginx / Caddy 配置 HTTPS（如 Let's Encrypt）。
- 启用 HTTPS 后，在后端 `.env` 中设置 `FLASK_ENV=production`，使 Cookie 带上 `Secure` 标志（见 `config.py` 的 `ProductionConfig`）。
- 确保 `SECRET_KEY` 与 `SUBSCRIPTION_ENCRYPTION_KEY` 已设为生产专用的随机值，并妥善保管、不要提交到版本库。
- `/sub/{token}` 接口无需登录，仅靠 token 校验，请勿在公开渠道泄露订阅链接。

---

## 5. 部署后验证

1. 访问站点，确认能打开登录页。
2. 若尚未初始化，登录页会提示「系统尚未初始化」，按 [2.4](#24-初始化系统创建管理员) 执行 `flask --app run init-admin` 后刷新。
3. 使用管理员账户登录。
4. 添加一个原始订阅并新建输出订阅，复制订阅链接在客户端中测试拉取。
5. 检查生产环境已显式配置 `SUBSCRIPTION_ENCRYPTION_KEY` 和 `REDIS_URL`，并确认原始订阅强制刷新成功。
6. 在管理员「系统设置」中配置输出订阅缓存时间；在原始订阅编辑页配置各自的节点缓存时间。普通拉取、预览和下载优先命中输出缓存，“立即刷新”只绕过并覆盖输出缓存。

---

## 6. 升级

```bash
# 拉取新代码后
cd backend && source .venv/bin/activate
pip install -r requirements.txt        # 同步依赖
sudo systemctl restart unisub          # 重启后 create_all() + _apply_schema_updates() 自动同步新增表和字段

cd ../frontend
npm install && npm run build           # 重新构建并部署 dist/
```

> 升级不需要重新初始化；已存在管理员账户时 `init-admin` 不会重复创建。
