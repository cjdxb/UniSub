# UniSub 前端

UniSub 订阅转换工具的 Web 管理前端，依据 `docs/` 下的需求 / 接口 / 技术方案与 UI 设计稿实现。

## 技术栈

- Vue 3 + `<script setup>` + TypeScript
- Vite
- Vue Router（含未初始化检测 / 登录 / 管理员路由守卫；系统初始化由后端命令行完成）
- Pinia（`auth` / `app` 两个 store）
- Axios（统一封装后端 `{ success, data | error }` 响应）
- 轻量自研 i18n（中文 / English 运行时切换，按 `messageKey` 渲染后端错误）
- 设计系统 CSS（`src/styles/design.css`，Emerald 主题，浅色 / 深色）

UI 完整复刻设计稿（卡片式、IBM Plex 字体、侧边栏 + 顶栏布局、抽屉 / 弹窗 / Toast / 校验等），
未引入第三方组件库，组件位于 `src/components/ui`。

## 目录结构

```
src/
  api/            # Axios 封装 + 按领域划分的接口模块 + DTO 类型
  components/
    ui/           # Button/Field/Modal/Drawer/Tabs/Toast 等通用组件
    Icon.vue      # Lucide 风格线性图标
  composables/    # toast 队列
  i18n/           # 反应式 locale、t()/tf()、错误码文案
  layouts/        # AppLayout（侧边栏 + 顶栏 + 客户端接入说明）
  pages/          # Login/Sources/Conversions/Rules/Settings/Admin
  router/         # 路由与守卫
  stores/         # auth / app
  styles/         # 设计系统 CSS
  utils/          # 日期、token 状态、YAML 高亮
```

## 开发

前端默认通过 Vite 代理把 `/api` 与 `/sub` 转发到后端（默认 `http://127.0.0.1:5001`，
可用 `VITE_API_TARGET` 覆盖）。代理会保留前端 Host，因此后端生成的订阅链接仍指向前端
（例如 `http://localhost:5173/sub/...`），再由前端入口转发拉取，不会暴露后端端口。
请先启动 `backend/`（Flask）。

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

## 构建 / 类型检查

```bash
npm run type-check
npm run build      # 产物输出到 dist/
```

## 与后端的对应关系

- 登录态走 HttpOnly Cookie，所有请求 `withCredentials: true`；401 自动跳回登录页。
- 接口字段以后端实际实现为准（例如创建输出订阅使用 `sourceIds` / `tokenDays`）。
- 敏感信息遵循设计原则：原始订阅 URL 不回显完整值，token 仅在创建 / 重置 / 复制时返回完整链接，
  页面常规展示脱敏链接。
- 多语言：界面文案与后端错误码（`error.code`）均通过 i18n 渲染，用户自定义内容（订阅名、规则名、
  节点名等）不翻译。
```
