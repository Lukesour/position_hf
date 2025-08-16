### 面向 Hugging Face Spaces + Supabase 的部署架构设计

下述设计将你的现有 FastAPI 后端与 React 前端整合为一个可在 Hugging Face Spaces 运行的 Docker Space，使用 Supabase 作为数据库与用户认证（Auth）。同时保留现有的 WebSocket 实时进度推送机制，并将持久化的业务数据落在 Supabase Postgres 中。

---

### 总览架构图

```mermaid
graph LR
  subgraph Browser["用户浏览器"]
    FE["React 前端（静态资源）"]
    WSClient["WebSocket 客户端"]
    SupabaseJS["supabase-js（Auth + 存储）"]
  end

  subgraph HF["Hugging Face Space（Docker）"]
    API["FastAPI 后端（Uvicorn）"]
    Static["StaticFiles 提供 React 构建产物"]
    PM["ProgressManager（内存会话进度）"]
    AS["AnalysisService（调用 Gemini + 相似案例 + 雷达分）"]
  end

  subgraph Supabase["Supabase Cloud"]
    Auth["GoTrue Auth（JWT）"]
    DB["Postgres（RLS）"]
    Storage["Storage（可选）"]
    JWKS["Auth JWKS 公钥"]
  end

  FE -- HTTPS --> API
  WSClient -- WSS: /ws/analysis/{session_id} --> API
  FE -- supabase-js HTTPS --> Auth
  FE -- supabase-js HTTPS --> DB
  FE -- supabase-js HTTPS --> Storage
  API -- HTTPS: Postgres/REST/Client --> DB
  API -- HTTPS: JWKS --> JWKS
  API -. 内存 .-> PM
  API --> Static
  AS --> API
```

---

### 文件与文件夹结构

在现有仓库基础上新增 Space 所需文件，并对现有前后端少量适配：

```
SchoolPositioningV11_position/
  backend/
    app/
      main.py
      # 将挂载前端构建产物的 StaticFiles（/ 前缀或 /app 前缀），并保留现有 API 与 WS
    config/
      settings.py
      # 适配 Supabase 环境变量（SUPABASE_*）与 DATABASE_URL（优先使用）
    services/
      analysis_service.py
      progress_manager.py
      # 保持 WebSocket 进度与分析逻辑
    requirements.txt
  frontend/
    src/
      services/
        api.ts
        # 适配 API_BASE_URL 和 WS URL 的自动推断（同源优先）
    package.json
  data/
    # 仍用于离线数据读取（如现有）
  # 下面为 Hugging Face Space 的新增文件
  Dockerfile
  space_entry.sh
  huggingface.yaml
  SPACE_README.md
```

- Dockerfile: 使用多阶段构建，先构建 React 前端，再安装 Python 依赖，最终镜像启动 FastAPI（Uvicorn），并由 FastAPI `StaticFiles` 提供前端静态资源。
- space_entry.sh: 容器启动脚本，加载环境变量，启动 `uvicorn backend.app.main:app --host 0.0.0.0 --port 7860`（Spaces 默认端口 7860）。
- huggingface.yaml: 指定 Space 使用 `sdk: docker`，并配置容器端口。
- SPACE_README.md: 给 Hugging Face Space 页面使用的说明文档。

---

### 每个部分的作用

- 前端（`frontend/`）
  - React 单页应用：引导用户登录（Supabase Auth）、填写背景、发起分析请求、订阅 WebSocket 进度、展示分析结果。
  - 通过 `supabase-js` 直接与 Supabase Auth 建立用户会话，并在请求 FastAPI 时附带 JWT。
  - 计算 API 基础 URL 和 WS URL：优先使用同源域名（Space URL），在本地开发 fallback 到 `http://localhost:8000`。

- 后端（`backend/`）
  - FastAPI + Uvicorn：提供 REST API 和 WebSocket。
  - `progress_manager.py`：基于内存的会话进度推送（WebSocket）。
  - `analysis_service.py`：业务核心。调用相似案例服务、Gemini 服务、雷达评分，流程中通过 `progress_manager` 推送进度。
  - `settings.py`：统一读取 Hugging Face Space Secrets 和 Supabase 环境变量（DB 连接、JWT 验证、公钥 JWKS 地址、Gemini Key 等）。

- Hugging Face Space（Docker）
  - 承载前端静态资源和后端服务于同一容器，同源减少 CORS/WS 问题。
  - 通过 Space Secrets 注入敏感信息（Supabase URL、ANON KEY、JWT SECRET、DATABASE_URL、GEMINI_API_KEY 等）。

- Supabase（Auth + DB + 可选 Storage）
  - Auth（GoTrue）：用户注册/登录与 JWT 签发。
  - Postgres：持久化分析请求、分析结果与用户配置。
  - JWKS：后端可通过公钥验证前端附带的 Supabase JWT。
  - Storage（可选）：如需存放用户上传附件或静态大对象。

---

### 状态存储位置

- 瞬时状态（Session Progress）
  - 存放位置：后端容器内存（`ProgressManager.session_progress` 和 `connections`）。
  - 生命周期：WebSocket 连接期；分析完成或连接断开即清理。
  - 说明：Hugging Face Space 单实例默认可行；若未来水平扩展，需要外部状态存储（如 Redis 或 Supabase Realtime/DB）。

- 持久状态（业务与审计）
  - 存放位置：Supabase Postgres
  - 表设计（建议）：
    - `users`（对齐 Supabase Auth 的 `auth.users`，应用侧可维护镜像或直接引用 `auth.uid`）
    - `analysis_runs`：分析请求与生命周期
    - `analysis_reports`：最终报告 JSON
    - `progress_events`：可选，进度事件审计（JSONB）
  - 示例 DDL（Postgres）：
    ```sql
    create table if not exists public.analysis_runs (
      id uuid primary key default gen_random_uuid(),
      user_id uuid not null references auth.users(id) on delete cascade,
      session_id text not null,
      status text not null check (status in ('queued','running','succeeded','failed')),
      created_at timestamptz not null default now(),
      finished_at timestamptz
    );

    create table if not exists public.analysis_reports (
      run_id uuid primary key references public.analysis_runs(id) on delete cascade,
      report jsonb not null,
      created_at timestamptz not null default now()
    );

    create table if not exists public.progress_events (
      id bigserial primary key,
      run_id uuid not null references public.analysis_runs(id) on delete cascade,
      event jsonb not null,
      created_at timestamptz not null default now()
    );

    -- RLS 规则（仅允许用户访问自己的数据）
    alter table public.analysis_runs enable row level security;
    alter table public.analysis_reports enable row level security;
    alter table public.progress_events enable row level security;

    create policy "user_owns_runs" on public.analysis_runs
      for all using (auth.uid() = user_id);

    create policy "user_owns_reports" on public.analysis_reports
      for all using (exists (select 1 from public.analysis_runs r where r.id = analysis_reports.run_id and r.user_id = auth.uid()));

    create policy "user_owns_progress" on public.progress_events
      for all using (exists (select 1 from public.analysis_runs r where r.id = progress_events.run_id and r.user_id = auth.uid()));
    ```

---

### 服务之间如何连接

- 前端 → 后端（HTTPS 同源）
  - REST：`/api/start-analysis` 返回 `session_id`；随后 `POST /api/analyze/{session_id}` 发起分析，返回报告（同时 WebSocket 推送进度）。
  - WebSocket：`/ws/analysis/{session_id}`，用于进度推送。
  - 认证：前端将 Supabase JWT（`access_token`）放入 `Authorization: Bearer <token>` 头；后端验证。

- 后端 → Supabase
  - Auth 验证：后端通过 Supabase JWKS 校验前端随请求附带的 JWT（推荐）或使用 `SUPABASE_JWT_SECRET` 本地验签。
  - 数据库：使用 `DATABASE_URL`（Supabase 提供）连接 Postgres，写入 `analysis_runs`、`analysis_reports`、可选 `progress_events`。
  - 存储（可选）：通过 `supabase-py` 或 HTTP 上传/下载文件。

- 前端 → Supabase
  - 使用 `supabase-js` 完成注册/登录、会话管理、读取/写入用户数据（如允许用户查看历史报告列表）。

- 后端内部
  - `AnalysisService` 驱动完整分析流程，阶段性通知 `ProgressManager`，后者经 WebSocket 推送到浏览器。
  - `StaticFiles` 将 `frontend/build` 静态资源挂载到 `/`，实现单容器同源部署。

---

### URL 与网络连通

- 生产（Space）
  - 同源：`https://<your-space-namespace>-<space-name>.hf.space`
  - REST：同源 `/api/*`
  - WS：同源 `wss://<space>/ws/analysis/{session_id}`
  - 无需 CORS 特别设置（同源）；若拆分前后端为不同 Spaces，则需在后端开启对前端域名的 CORS。

- 本地开发
  - 前端：`http://localhost:3000`
  - 后端：`http://localhost:8000`（WS：`ws://localhost:8000`）
  - CORS：允许 `localhost:3000`。

---

### 环境变量与 Secrets（在 Hugging Face Space 配置）

- Supabase
  - `SUPABASE_URL`: `https://<project>.supabase.co`
  - `SUPABASE_ANON_KEY`: 前端公开 key（也可放到前端构建时注入）
  - `SUPABASE_SERVICE_ROLE_KEY`: 仅后端使用（如需要服务端特权操作）
  - `SUPABASE_JWT_SECRET`: JWT 验签密钥（或使用 JWKS 流程）
  - `SUPABASE_JWKS_URL`: `https://<project>.supabase.co/auth/v1/jwks`
  - `DATABASE_URL`: Supabase 提供的完整 Postgres 连接串（含用户、密码、host、port、db）

- 应用
  - `GEMINI_API_KEY`: 现有 Gemini Key
  - `LOG_LEVEL`: `INFO` 或 `DEBUG`
  - 可选：`PUBLIC_API_BASE_URL`（仅在复杂代理时需要）

---

### 前后端适配要点（关键改造点）

- 后端（`backend/app/main.py`）
  - 在 FastAPI 中挂载 React 构建产物：
    - 使用 `from fastapi.staticfiles import StaticFiles` 将 `frontend/build` 挂到 `/`。
    - 未匹配的路由返回 `index.html`（适配 SPA 刷新）。
  - CORS：生产同源无需开放；开发允许 `http://localhost:3000`。
  - 认证中间件：解析 `Authorization: Bearer <token>`，通过 Supabase JWKS 验签（推荐）或本地 `SUPABASE_JWT_SECRET`。

- 后端（`backend/config/settings.py`）
  - 读取 `DATABASE_URL` 优先，其次拼接 `DB_*` 字段。
  - 新增 `SUPABASE_URL`、`SUPABASE_JWKS_URL`、`SUPABASE_JWT_SECRET`。
  - 不要硬编码默认 `GEMINI_API_KEY`。

- 前端（`frontend/src/services/api.ts`）
  - API Base URL 自动推断同源：
    ```ts
    const getBaseURL = () => {
      if (typeof window !== 'undefined') {
        return `${window.location.origin}`;
      }
      return process.env.REACT_APP_API_URL || 'http://localhost:8000';
    };
    const API_BASE_URL = getBaseURL();
    ```
  - WebSocket URL 动态：
    ```ts
    const getWsUrl = (sessionId: string) => {
      if (typeof window !== 'undefined') {
        const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
        const host = window.location.host; // 同源
        return `${scheme}://${host}/ws/analysis/${sessionId}`;
      }
      return `ws://localhost:8000/ws/analysis/${sessionId}`;
    };
    ```
  - 在 Axios 请求拦截器中注入 Supabase JWT（从 `supabase-js` 读取 session，若存在则设置 `Authorization`）。

---

### Space 端文件示例

- `Dockerfile`（多阶段，简化示例）
  ```dockerfile
  FROM node:18-bullseye as frontend
  WORKDIR /app/frontend
  COPY frontend/package*.json ./
  RUN npm ci
  COPY frontend/ ./
  RUN npm run build

  FROM python:3.11-slim
  WORKDIR /app
  COPY backend/ ./backend/
  COPY data/ ./data/
  COPY --from=frontend /app/frontend/build ./frontend/build
  COPY backend/requirements.txt ./requirements.txt
  RUN pip install -r requirements.txt
  COPY space_entry.sh ./space_entry.sh
  RUN chmod +x ./space_entry.sh
  EXPOSE 7860
  CMD ["./space_entry.sh"]
  ```

- `space_entry.sh`
  ```bash
  #!/usr/bin/env bash
  set -e
  export PORT=${PORT:-7860}
  exec uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT
  ```

- `huggingface.yaml`
  ```yaml
  sdk: docker
  app_port: 7860
  ```

- `SPACE_README.md`
  - 说明如何登录、发起分析、环境变量列表、隐私与限流说明等。

---

### 运行与部署流程（高层）

- 本地开发
  - 分别启动前后端，前端读取本地 `.env` 中的 `REACT_APP_SUPABASE_URL`、`REACT_APP_SUPABASE_ANON_KEY`。
  - 后端使用本地 `.env` 或 `config.env`，连接到 Supabase 数据库或本地 Postgres。

- 部署到 Hugging Face Space
  - 新建 Docker 型 Space，将整个项目推送到该 Space 仓库。
  - 在 Space Settings 中配置 Secrets（见上文）。
  - Space 自动构建并运行；通过 Space URL 访问，前后端同源运行。

---

### 安全与策略

- 使用 Supabase RLS，确保用户仅能访问自己的分析数据。
- 后端只作数据落库与生成报告的“服务端可信边界”，验证来自前端的 JWT。
- 不在代码中硬编码任何密钥；所有敏感信息使用 Space Secrets。
- WebSocket 仅以 session_id 为路由参数，不含个人隐私；敏感结果仅通过受保护的 REST 返回并落库。

---

### 可扩展性与替代方案

- 多实例/水平扩展：将 `ProgressManager` 的会话状态迁移到外部（Redis、Supabase Realtime 或 DB 轮询+SSE）。
- 分离前后端为两个 Spaces：
  - 前端：`Static` Space（纯静态），后端：`Docker` Space。此时需在后端开启 CORS，并将前端域名加入 allowlist。
- 日志与监控：引入 OpenTelemetry/Prometheus（自建或第三方）；
- 限流与队列：在后端增加队列（RQ/Celery）或以 Supabase 任务表 + 状态机控制。

---

- 对现有工程的影响
  - 无需大改业务逻辑；仅需：
    - 后端：增加 StaticFiles 挂载、JWT 验证中间件、环境变量读取扩展；
    - 前端：API/WS URL 同源推断、Axios 加载 JWT；
    - 新增 Space 文件（Dockerfile、entry.sh、huggingface.yaml）。

- 关键接口保持不变：
  - `POST /api/start-analysis`，`POST /api/analyze/{session_id}`，`GET /api/universities`，`GET /api/majors`；
  - `WS /ws/analysis/{session_id}` 实时进度。



