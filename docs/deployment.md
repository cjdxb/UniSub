# UniSub 部署说明

本文档以单台 Linux 服务器（Debian / Ubuntu）为例，使用以下架构部署 UniSub：

```text
浏览器 / 订阅客户端
        |
     Nginx :80/:443
        |-- /、/assets  -> frontend/dist 静态文件
        `-- /api、/sub  -> Gunicorn :5001 -> Flask
                                      |
                               MySQL / SQLite、Redis
```

UniSub 分为两部分：

- **后端**（`backend/`）：Flask 应用，提供 `/api/**` 管理接口与 `/sub/{token}` 订阅拉取接口。
- **前端**（`frontend/`）：Vue 3 + Vite，构建为静态文件后由 Nginx 托管。

本文约定项目部署在 `/opt/unisub`，前端站点目录为 `/var/www/unisub`。如果实际目录不同，请同步替换命令和配置中的路径。

---

## 1. 环境要求

| 组件 | 版本 | 说明 |
| --- | --- | --- |
| uv | 最新稳定版 | 管理 Python 版本、虚拟环境和依赖锁 |
| Python | 3.11+（推荐 3.12） | 运行后端 |
| Node.js | 18+ | 仅用于构建前端静态文件 |
| 数据库 | SQLite（默认）或 MySQL 5.7+/8.0 | 生产环境建议使用 MySQL |
| Redis | 6.2+ | 缓存生成后的订阅配置 |
| Gunicorn | 21+ | 生产环境 WSGI 服务器 |
| Nginx | 1.18+ | 托管前端并反向代理后端 |

将项目代码放到 `/opt/unisub`，并创建运行服务的系统用户：

```bash
sudo useradd --system --home /opt/unisub --shell /usr/sbin/nologin unisub
sudo chown -R unisub:unisub /opt/unisub
```

> 如果 `unisub` 用户已经存在，可跳过 `useradd`。生产服务器不建议使用 `root` 运行 Gunicorn。

---

## 2. 使用 uv 部署后端

### 2.1 安装 uv

使用官方独立安装器将 `uv` 安装到 `/usr/local/bin`，供部署用户和 systemd 共用：

```bash
curl -LsSf https://astral.sh/uv/install.sh \
  | sudo env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh
uv --version
```

安装脚本支持 x86_64 和 ARM64 Linux。生产环境如需固定 `uv` 版本，可将 URL 改为 `https://astral.sh/uv/<版本>/install.sh`。

项目根目录的 `.python-version` 固定开发 Python 为 3.12；`pyproject.toml` 声明支持 Python 3.11+。同步生产环境：

```bash
cd /opt/unisub
sudo -u unisub uv python install 3.12
sudo -u unisub uv sync --locked --no-dev --extra production
```

使用 MySQL 时同时启用 `mysql` 可选依赖：

```bash
cd /opt/unisub
sudo -u unisub uv sync --locked --no-dev --extra production --extra mysql
```

`--locked` 会校验 `pyproject.toml` 与仓库中提交的 `uv.lock` 一致，并阻止部署时意外修改锁文件。虚拟环境统一位于 `/opt/unisub/.venv`。

验证：

```bash
cd /opt/unisub
sudo -u unisub uv run --locked --no-dev --extra production python --version
sudo -u unisub uv run --locked --no-dev --extra production gunicorn --version
```

### 2.2 配置环境变量

复制示例配置：

```bash
cd /opt/unisub/backend
cp .env.example .env
chmod 600 .env
```

后端固定读取 `backend/.env`。系统中显式导出的同名环境变量优先级更高，不会被 `.env` 覆盖。管理员后台中的“系统设置”保存在数据库中，不属于此文件。

生产环境配置示例：

```dotenv
FLASK_ENV=production
FLASK_HOST=127.0.0.1
FLASK_PORT=5001
SECRET_KEY=替换为随机密钥

# SQLite 建议使用绝对路径；MySQL 配置见下文。
DATABASE_URL=sqlite:////var/lib/unisub/unisub.db

REDIS_URL=redis://:替换为Redis密码@127.0.0.1:6379/0
REDIS_KEY_PREFIX=unisub

SUBSCRIPTION_ENCRYPTION_KEY=替换为Fernet密钥

# 本文的多 worker Gunicorn 配置要求使用共享会话目录。
SESSION_TYPE=filesystem
SESSION_TIMEOUT_SECONDS=3600
SESSION_FILE_DIR=/var/lib/unisub/flask-session
```

关键变量：

| 变量 | 说明 |
| --- | --- |
| `FLASK_ENV` | 生产环境必须设为 `production`，以启用安全 Cookie |
| `FLASK_HOST` / `FLASK_PORT` | 仅供 Flask 内置服务器使用；Gunicorn 使用独立配置 |
| `SECRET_KEY` | **必须修改**，用于 session 签名 |
| `DATABASE_URL` | SQLite 或 MySQL 的 SQLAlchemy 连接地址 |
| `REDIS_URL` | Redis 连接地址；生产环境建议配置密码 |
| `REDIS_KEY_PREFIX` | 多个实例共用 Redis 时必须使用不同前缀 |
| `SUBSCRIPTION_ENCRYPTION_KEY` | **必须设置并妥善备份**，用于加密原始订阅 URL；丢失后既有数据无法解密 |
| `SESSION_TYPE` | 单 worker 可使用 `cachelib`；多 worker 必须使用共享的 `filesystem` |
| `SESSION_FILE_DIR` | `SESSION_TYPE=filesystem` 时所有 worker 共用的可写目录 |

生成随机密钥：

```bash
# SECRET_KEY
cd /opt/unisub
uv run --locked --no-dev python \
  -c "import secrets; print(secrets.token_urlsafe(48))"

# SUBSCRIPTION_ENCRYPTION_KEY
uv run --locked --no-dev python \
  -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

创建运行时目录并设置权限：

```bash
sudo install -d -o unisub -g unisub -m 750 /var/lib/unisub
sudo install -d -o unisub -g unisub -m 700 /var/lib/unisub/flask-session
sudo chown unisub:unisub /opt/unisub/backend/.env
```

> 如果继续使用默认相对路径 `sqlite:///unisub.db`，数据库文件会位于 Gunicorn 的工作目录 `/opt/unisub/backend`。生产环境使用 `/var/lib/unisub` 这样的独立可写目录更便于权限控制和备份。

### 2.3 准备数据库

应用启动时会通过 `Base.metadata.create_all()` 自动创建所需数据表，首次部署无需手动建表。

使用 MySQL 时需先创建数据库和专用用户，然后在 `.env` 中配置连接：

```sql
CREATE DATABASE unisub CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'unisub'@'127.0.0.1' IDENTIFIED BY '替换为数据库密码';
GRANT ALL PRIVILEGES ON unisub.* TO 'unisub'@'127.0.0.1';
FLUSH PRIVILEGES;
```

```dotenv
DATABASE_URL=mysql+pymysql://unisub:URL编码后的密码@127.0.0.1:3306/unisub?charset=utf8mb4
```

> 密码中若含有 `@`、`:`、`/`、`#` 等字符，必须先进行 URL 编码。

当前版本通过启动时 `create_all()` 建表，并由 `_apply_schema_updates()`（`backend/app/extensions.py`）对部分历史新增字段执行幂等更新。项目尚未启用完整的 Alembic 版本迁移，升级前仍应备份数据库。

### 2.4 初始化系统（创建管理员）

系统初始化不在前端页面进行。首次部署时执行：

```bash
cd /opt/unisub/backend
sudo -u unisub uv run --locked --no-dev --extra production \
  flask --app run init-admin
```

命令会交互式提示：

- 管理员用户名：3–32 字符，仅字母、数字、下划线。
- 管理员密码：至少 8 个字符，需二次确认。

初始化会校验 `backend/app/seeds/` 中的规则与三种平台模板，然后把它们连同默认管理员账户、系统默认配置一起写入数据库。种子文件只用于初始化；应用运行和配置生成只读取数据库。

非交互式初始化（注意明文密码可能被 shell 历史或进程审计记录）：

```bash
sudo -u unisub uv run --locked --no-dev --extra production flask \
  --app run init-admin --username admin --password '替换为强密码'
```

查看初始化状态：

```bash
sudo -u unisub uv run --locked --no-dev --extra production \
  flask --app run setup-status
```

若数据库中已存在可用的管理员账户，命令会报错退出，不会重复创建。

从旧版本升级且数据库缺少系统规则或某个平台模板时，需要显式补装：

```bash
sudo -u unisub uv run --locked --no-dev --extra production \
  flask --app run install-missing-seeds
```

该命令仅新增缺失记录，不覆盖管理员已经保存在数据库中的规则或模板。应用启动不会自动补装或回退种子。补装后请在管理页面校验实际数据库内容；记录缺失、禁用或格式错误会使对应配置生成直接失败。

---

## 3. Gunicorn 生产环境部署

Flask 内置服务器仅适用于开发和临时验证：

```bash
cd /opt/unisub/backend
uv run --locked --no-dev python run.py
```

生产环境使用 Gunicorn，并交给 systemd 托管。

### 3.1 Gunicorn 配置

创建 `/etc/unisub/gunicorn.conf.py`：

```python
import os

bind = os.getenv("GUNICORN_BIND", "127.0.0.1:5001")
workers = int(os.getenv("GUNICORN_WORKERS", "2"))
worker_class = "sync"
threads = int(os.getenv("GUNICORN_THREADS", "4"))

# 拉取和转换上游订阅可能耗时较长。
timeout = int(os.getenv("GUNICORN_TIMEOUT", "120"))
graceful_timeout = 30
keepalive = 5

# 定期回收 worker，降低长时间运行后的内存累积风险。
max_requests = 1000
max_requests_jitter = 100

accesslog = "-"
errorlog = "-"
capture_output = True
loglevel = os.getenv("GUNICORN_LOG_LEVEL", "info")

# 只信任同机 Nginx 发来的 X-Forwarded-* 请求头。
forwarded_allow_ips = "127.0.0.1"
```

```bash
sudo install -d -m 755 /etc/unisub
sudo editor /etc/unisub/gunicorn.conf.py
```

> 上面的 `workers = 2` 要求 `.env` 使用 `SESSION_TYPE=filesystem`，且所有 worker 共享同一个 `SESSION_FILE_DIR`。如果仍使用默认 `SESSION_TYPE=cachelib`，请将 worker 数量设为 `1`，否则登录态不会在进程间共享。

可以根据 CPU 和内存通过 systemd 环境变量覆盖 `GUNICORN_WORKERS`、`GUNICORN_THREADS` 和 `GUNICORN_TIMEOUT`。增加 worker 前应先确认数据库、Redis 和会话目录能够承受并发。

### 3.2 systemd 服务

创建 `/etc/systemd/system/unisub.service`：

```ini
[Unit]
Description=UniSub Gunicorn backend
After=network-online.target redis-server.service
Wants=network-online.target

[Service]
Type=simple
User=unisub
Group=unisub
WorkingDirectory=/opt/unisub/backend
EnvironmentFile=/opt/unisub/backend/.env
Environment=PATH=/opt/unisub/.venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin
ExecStart=/opt/unisub/.venv/bin/gunicorn --config /etc/unisub/gunicorn.conf.py run:app
ExecReload=/bin/kill -s HUP $MAINPID
KillSignal=SIGQUIT
TimeoutStopSec=30
Restart=on-failure
RestartSec=5
PrivateTmp=true
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
```

> 部分发行版的 Redis unit 名称是 `redis.service`。如果 `redis-server.service` 不存在，请按实际名称修改或从 `After` 中移除。

加载并启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now unisub
sudo systemctl status unisub
```

查看日志和重载：

```bash
sudo journalctl -u unisub -f
sudo systemctl reload unisub
```

先从服务器本机验证后端：

```bash
curl --fail http://127.0.0.1:5001/api/health
```

Gunicorn 只监听 `127.0.0.1`，不要直接将 5001 端口暴露到公网。

---

## 4. 前端构建与部署

前端在构建后不需要常驻 Node.js 进程。浏览器始终通过同源的 `/api` 和 `/sub` 访问后端，因此生产构建无需配置独立的 API 域名。

### 4.1 构建静态文件

```bash
cd /opt/unisub/frontend
npm ci
npm run build
```

`npm run build` 会先执行 TypeScript 类型检查，再将产物输出到 `frontend/dist/`。

### 4.2 发布到 Nginx 站点目录

```bash
sudo install -d -o www-data -g www-data -m 755 /var/www/unisub
sudo rsync -a --delete /opt/unisub/frontend/dist/ /var/www/unisub/
sudo chown -R www-data:www-data /var/www/unisub
```

`rsync --delete` 会删除 `/var/www/unisub/` 中上一个版本遗留的静态文件，因此不要将配置、证书或用户数据放在该目录中。

如果 Nginx 的运行用户不是 `www-data`（例如 CentOS / RHEL 常用 `nginx`），请替换目录属主。

---

## 5. Nginx 配置

创建 `/etc/nginx/sites-available/unisub`：

```nginx
upstream unisub_backend {
    server 127.0.0.1:5001;
    keepalive 16;
}

server {
    listen 80;
    listen [::]:80;
    server_name your-domain.com;

    root /var/www/unisub;
    index index.html;
    client_max_body_size 10m;

    # Vite 生成的带哈希静态资源可以长期缓存。
    location ^~ /assets/ {
        try_files $uri =404;
        expires 1y;
        add_header Cache-Control "public, immutable";
        access_log off;
    }

    # index.html 不长期缓存，以便发布后及时加载新资源。
    location = /index.html {
        try_files $uri =404;
        expires -1;
        add_header Cache-Control "no-cache";
    }

    # Flask 管理 API。proxy_pass 不带 URI，原始 /api/... 路径会保留。
    location ^~ /api/ {
        proxy_pass http://unisub_backend;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;
    }

    # 客户端订阅拉取接口。
    location ^~ /sub/ {
        proxy_pass http://unisub_backend;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;
    }

    # Vue Router history 模式：未命中静态文件时回退到 index.html。
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

启用站点并检查配置：

```bash
sudo ln -s /etc/nginx/sites-available/unisub /etc/nginx/sites-enabled/unisub
sudo nginx -t
sudo systemctl reload nginx
```

如果站点已经启用，不要重复创建软链接。CentOS / RHEL 可将 `server` 配置直接放入 `/etc/nginx/conf.d/unisub.conf`。

### 5.1 配置 HTTPS

生产环境必须使用 HTTPS，否则 `FLASK_ENV=production` 设置的 Secure Cookie 不会通过 HTTP 发送，导致无法保持登录状态。

可以使用 Certbot 自动申请证书并修改 Nginx 配置：

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

完成后检查：

```bash
sudo nginx -t
sudo systemctl reload nginx
curl -I https://your-domain.com/
```

如果 TLS 在负载均衡器或 CDN 上终止，仍需确保它向 Nginx 传递正确协议，并确认后端最终收到的 `X-Forwarded-Proto` 为 `https`。

---

## 6. 防火墙、权限与备份

- 公网只开放 `80/tcp` 和 `443/tcp`；Gunicorn 的 `5001/tcp`、MySQL 的 `3306/tcp` 和 Redis 的 `6379/tcp` 应仅允许受信网络访问。
- `.env` 权限保持为 `600`，不要提交到版本库。
- 妥善备份 `SECRET_KEY` 和 `SUBSCRIPTION_ENCRYPTION_KEY`。尤其是加密密钥丢失后，数据库中的既有原始订阅 URL 无法恢复。
- 使用 SQLite 时备份 `/var/lib/unisub/unisub.db`；使用 MySQL 时执行常规逻辑备份。
- 同时备份数据库、`.env` 和管理员自定义配置，并定期验证恢复流程。
- `/sub/{token}` 无需登录，仅依靠 token 校验，请勿公开订阅链接。

---

## 7. 部署后验证

1. 检查后端服务：`systemctl status unisub`。
2. 检查后端健康接口：`curl --fail http://127.0.0.1:5001/api/health`。
3. 检查 Nginx 配置：`nginx -t`。
4. 访问 `https://your-domain.com`，确认登录页正常显示。
5. 如果尚未初始化，按 [2.4](#24-初始化系统创建管理员) 创建管理员后刷新页面。
6. 登录后台，添加原始订阅并创建输出订阅。
7. 用客户端拉取 `/sub/{token}`，确认返回内容及域名、协议均正确。
8. 检查 `.env` 已显式设置 `SUBSCRIPTION_ENCRYPTION_KEY`、`SECRET_KEY` 和 `REDIS_URL`。
9. 查看 `journalctl -u unisub` 与 Nginx 日志，确认没有持续的 4xx、5xx 或 worker timeout。

---

## 8. 升级与回滚

升级前先备份数据库和 `.env`，再更新代码。

后端：

```bash
cd /opt/unisub
sudo -u unisub uv sync --locked --no-dev --extra production
sudo systemctl restart unisub
sudo systemctl status unisub
```

MySQL 部署需在 `uv sync` 命令末尾保留 `--extra mysql`。如果 `pyproject.toml` 已修改但 `uv.lock` 尚未更新，部署会因 `--locked` 失败；应先在开发环境执行 `uv lock`、完成测试并提交新的锁文件。

前端：

```bash
cd /opt/unisub/frontend
npm ci
npm run build
sudo rsync -a --delete dist/ /var/www/unisub/
sudo systemctl reload nginx
```

验证：

```bash
curl --fail http://127.0.0.1:5001/api/health
curl --fail https://your-domain.com/api/health
```

升级不需要重新执行 `init-admin`。当前版本启动时会自动创建新增表并应用部分幂等字段更新，但由于尚未使用完整的 Alembic 版本迁移，出现异常时应停止服务、恢复上一版本代码和升级前数据库备份，再重新启动。
