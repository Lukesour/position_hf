### 构建MVP分步计划（按实施顺序）

目标：一次只执行一个任务，极小粒度、可测试、单一关注点，完成后可在 Hugging Face Spaces 以单容器同源方式运行，前端接入 Supabase Auth，后端校验 JWT，保留 WebSocket 进度推送，逐步增加持久化能力。

- 注意：每个任务都提供“开始/结束”和“验收标准（测试方法）”。你可以把每条交给工程LLM顺序执行。

#### A. 本地后端最小可运行与健康检查
1) 设定后端本地运行基线
- **开始**：确认 `uvicorn backend.app.main:app --reload` 可启动。
- **结束**：服务启动且 `GET /` 返回 JSON。
- **验收**：`curl -s http://localhost:8000/ | jq .status` 输出 `running`。

2) 健康检查端点可用
- **开始**：确认 `GET /health` 存在。
- **结束**：响应 JSON 含 `status`、`gemini_api` 字段。
- **验收**：`curl -s http://localhost:8000/health | jq -r .status` 等于 `healthy`。

3) WebSocket 心跳与进度推送工作
- **开始**：确认 `WS /ws/analysis/{session_id}` 存在。
- **结束**：连接后能收到 `start` 事件，发送心跳不报错。
- **验收**：使用浏览器或 `wscat -c ws://localhost:8000/ws/analysis/<uuid>`，连接后立刻收到一条包含 `step_name: "start"` 的消息。

#### B. 前端本地可用与最小后端联通
4) 前端本地基线运行
- **开始**：`cd frontend && npm ci && npm start`。
- **结束**：开发服务器起于 `http://localhost:3000`。
- **验收**：页面能打开，无 404/红屏报错。

5) 基本 API 连通（不带认证）
- **开始**：在前端调用 `GET /health`。
- **结束**：页面能展示健康状态或在控制台打印返回数据。
- **验收**：浏览器 DevTools Network 中 `/health` 返回 200，且有 JSON。

#### C. 后端同源部署适配（静态资源挂载）
6) 后端挂载前端构建产物
- **开始**：为 `backend/app/main.py` 增加 `StaticFiles`，将 `frontend/build` 挂到 `/`，未匹配路由回退 `index.html`。
- **结束**：构建前端后，后端可直接提供静态页面。
- **验收**：
  - `cd frontend && npm run build`
  - 启动后端，访问 `http://localhost:8000` 加载前端应用（无 CORS）。

7) 开发环境 CORS 白名单最小配置
- **开始**：保留 `http://localhost:3000` 与 `http://127.0.0.1:3000`。
- **结束**：本地分离跑前后端不报 CORS。
- **验收**：前端对 `http://localhost:8000/api/*` 请求无 CORS 错误。

#### D. 前端同源 URL 自动推断与 WS URL 动态化
8) 前端 API Base URL 自动推断同源
- **开始**：修改 `frontend/src/services/api.ts`，`API_BASE_URL` 优先 `window.location.origin`，否则回退 `http://localhost:8000`。
- **结束**：本地同源和分离两种模式都可用。
- **验收**：本地通过后端托管静态资源访问时，网络请求指向同源域名。

9) 前端 WebSocket URL 动态生成
- **开始**：实现 `getWsUrl(sessionId)`：`wss`/`ws` + 同源 host + `/ws/analysis/{sessionId}`，Node 环境回退 `ws://localhost:8000/...`。
- **结束**：`WebSocketService` 使用该函数。
- **验收**：同源访问时，WS 连接 `wss://<host>/ws/analysis/{id}` 成功。

#### E. Supabase Auth（前端）
10) 前端集成 supabase-js
- **开始**：安装 `@supabase/supabase-js`，在 `frontend/src` 新建 `supabaseClient.ts`，读取 `REACT_APP_SUPABASE_URL`、`REACT_APP_SUPABASE_ANON_KEY`。
- **结束**：可通过 JS 控制台 `supabase.auth` 执行登录/登出。
- **验收**：本地 `.env` 配置后，使用 `supabase.auth.signInWithPassword` 能拿到 `access_token`。

11) Axios 拦截器自动注入 JWT
- **开始**：在 `api.ts` 请求拦截器从 `supabase.auth.getSession()` 读取 token，注入 `Authorization: Bearer <token>`。
- **结束**：请求头含 JWT（登录后）。
- **验收**：DevTools 中任一受保护 API 请求头包含 `Authorization: Bearer ...`。

12) 前端 UI 最简登录入口
- **开始**：在 `UserForm` 或顶层增加两个按钮：登录（邮箱+密码弹框）/登出。
- **结束**：能登录登出，并在状态区显示“已登录邮箱”。
- **验收**：登录成功后请求头带 token，登出后不再带。

#### F. Supabase JWT 校验（后端）
13) 后端 settings 扩展 Supabase 配置
- **开始**：在 `backend/config/settings.py` 增加 `SUPABASE_URL`、`SUPABASE_JWKS_URL`、`SUPABASE_JWT_SECRET`、`DATABASE_URL`，移除硬编码 `GEMINI_API_KEY` 默认值。
- **结束**：支持从环境变量读取；本地 `.env` 和 Space Secrets 兼容。
- **验收**：`/health` 中 `gemini_api` 字段根据环境变量变化。

14) 新建后端依赖函数验证 JWT
- **开始**：新增 `auth.py`（或在 `main.py` 内部的依赖）：
  - 从 `Authorization` 提取 Bearer token；
  - 使用 Supabase JWKS 验签（失败 fallback `SUPABASE_JWT_SECRET`）；
  - 将用户 `sub`/`aud` 注入 `request.state.user` 或返回 `dict`。
- **结束**：提供 `get_current_user` 依赖。
- **验收**：伪造 token 返回 401；真实 Supabase token 通过。

15) 保护关键 API
- **开始**：对 `POST /api/start-analysis`、`POST /api/analyze/{session_id}` 增加 `Depends(get_current_user)`。
- **结束**：未登录 401，登录后 200。
- **验收**：`curl -i -X POST .../api/start-analysis` 无 token 返回 401，带有效 Bearer 返回 200。

16) WebSocket 鉴权（最简）
- **开始**：WS 连接时从 `headers['authorization']` 验证，失败立即关闭。
- **结束**：未登录无法订阅进度。
- **验收**：无 token 的 WS 连接被拒；有 token 成功并收到 `start`。

#### G. 核心分析流最小闭环（受保护）
17) 启动分析流程闭环
- **开始**：前端调用 `startAnalysis()`，拿到 `session_id`，随后 `analyzeUserBackground(session_id, payload)`，同时建立 WS。
- **结束**：能收到进度事件，最终得到报告 JSON。
- **验收**：页面展示报告概览，控制台打印进度事件；后端日志显示阶段推进。

18) 错误兜底与用户友好文案
- **开始**：前端处理 503/429/超时提示；后端对网络/配额错误返回统一 503 文案（已存在，复核）。
- **结束**：异常路径 UX 可用。
- **验收**：断网/假 key 情况下，前端提示“网络问题/请稍后”，后端返回 503。

#### H. 数据持久化（Supabase Postgres，最小）
19) 在 Supabase 创建表与 RLS
- **开始**：在 Supabase SQL 编辑器执行 `architecture.md` 提供的 DDL，建 `analysis_runs`、`analysis_reports`（可暂不建 `progress_events`）。
- **结束**：表存在且启用 RLS，策略限制用户仅能访问自己的数据。
- **验收**：`select count(*) from public.analysis_runs;` 可执行；策略已创建。

20) 后端读 `DATABASE_URL`
- **开始**：在 `backend/models/database.py` 新增 `db_engine = create_engine(settings.database_url)`（从 `DATABASE_URL`），准备会话工厂。
- **结束**：不破坏现有 source/target 连接；新增 supabase 的 engine。
- **验收**：启动后端无异常；能创建一次简单连接并 `SELECT 1`。

21) 新建 ORM/SQL（最小）
- **开始**：创建 `models/run_models.py`：
  - `AnalysisRun(id uuid, user_id uuid, session_id text, status text, created_at, finished_at)`
  - `AnalysisReport(run_id uuid, report jsonb, created_at)`
- **结束**：模型可用于插入。
- **验收**：导入无错误；`db_engine` 上 `metadata.create_all()` 不执行（Supabase 已建表）。

22) 写入分析运行记录（开始/完成）
- **开始**：在 `POST /api/start-analysis` 创建 `analysis_runs` 记录（status=queued/running）。
- **结束**：在分析完成/失败后更新 `status` 与 `finished_at`。
- **验收**：触发一次分析后，Supabase 中能看到一条 run 记录，状态最终为 `succeeded` 或 `failed`。

23) 写入最终报告
- **开始**：在分析成功后，将 `report` 作为 JSONB 写入 `analysis_reports`（主键 run_id）。
- **结束**：同一 run 仅一条。
- **验收**：`select report->'school_recommendations' from public.analysis_reports limit 1;` 有数据。

24) 最小历史列表 API
- **开始**：新增 `GET /api/my-runs`（受保护），按 `user_id` 返回最近 N 条运行摘要。
- **结束**：仅返回当前用户数据（RLS 二次保障）。
- **验收**：登录用户能看到自己的 run 列表；换账号无交叉。

25) 最小报告查询 API
- **开始**：新增 `GET /api/my-reports/{run_id}`（受保护），返回该 run 的 `report`。
- **结束**：非本用户 403/404。
- **验收**：有效 run_id 返回 JSON 报告；无权限被拒绝。

#### I. 前端最小历史视图
26) 历史运行列表组件
- **开始**：在 `AnalysisReport` 页签或新建页，展示 `my-runs`（时间、状态）。
- **结束**：点击列表项可拉取 `my-reports/{run_id}`。
- **验收**：登录后能看到历史记录；未登录看不到入口。

27) 报告详情最小展示
- **开始**：渲染 `competitiveness.summary`、`school_recommendations.recommendations.length`、`radar_scores`。
- **结束**：UI 不需要精美，能稳定展示。
- **验收**：点击某个历史 run，页内看到对应报告要点。

#### J. Docker + Hugging Face Space（同源部署）
28) 新增 Dockerfile（多阶段）
- **开始**：创建根目录 `Dockerfile`（参考 `architecture.md`），先 build 前端，再复制到 Python 镜像，启动 `uvicorn`。
- **结束**：本地 `docker build` 成功。
- **验收**：`docker run -p 7860:7860 image` 后访问 `http://localhost:7860` 打开 SPA，API 与 WS 同源可用。

29) 新增 `space_entry.sh`
- **开始**：创建并赋可执行权限，读取 `$PORT`（默认为 7860），启动 uvicorn。
- **结束**：容器内执行正常。
- **验收**：`docker run` 时 ENTRYPOINT/ CMD 能正常启动。

30) 新增 `huggingface.yaml`
- **开始**：添加 `sdk: docker`、`app_port: 7860`。
- **结束**：文件存在。
- **验收**：无语法错误，Space 能识别。

31) 新增 `SPACE_README.md`
- **开始**：写明使用方法、环境变量、登录提示、限流/隐私。
- **结束**：文件存在。
- **验收**：渲染正常。

32) Space Secrets 配置
- **开始**：在 Space 设置面板添加：
  - `SUPABASE_URL`、`SUPABASE_ANON_KEY`、`SUPABASE_JWKS_URL`、`SUPABASE_JWT_SECRET`（若用）、
  - `DATABASE_URL`、`GEMINI_API_KEY`、`LOG_LEVEL`。
- **结束**：全部保存成功。
- **验收**：重启 Space 后 `/health` 显示 `gemini_api: configured`。

33) Space 端到端冒烟
- **开始**：打开 Space URL，登录 Supabase，发起一次分析。
- **结束**：WS 进度正常，报告返回，持久化成功。
- **验收**：Supabase 中新增 run+report；前端历史列表可见。

#### K. 稳定性与观测（MVP 范围内）
34) 进度事件最小审计（可选）
- **开始**：在分析关键阶段向日志打印结构化 JSON（替代落库）。
- **结束**：日志可追踪用户/会话/步骤。
- **验收**：查看 Space Logs，搜索某 session 的全链路事件。

35) 简易速率限制（可选）
- **开始**：对 `analyze` 增加用户级别速率限制（内存计数器，窗口 5 分钟 3 次）。
- **结束**：超限返回 429。
- **验收**：同用户连续触发 4 次，第 4 次返回 429。

36) 错误告警（可选）
- **开始**：将后端异常统一加上 `logger.exception`，并在 `/health` 添加最近一次错误时间戳。
- **结束**：Space 日志可快速定位错误。
- **验收**：制造一次异常，日志包含 stacktrace。

#### L. 文档与清理
37) `.env.example` 与 `backend/config.env.example` 更新
- **开始**：补充所有新环境变量占位。
- **结束**：本地一键可复制 `.env` 启动。
- **验收**：按文档配置后，本地端到端走通。

38) README（开发与部署）
- **开始**：在根 `SPACE_README.md` 或项目 README 增加“本地开发”、“部署到 Space”的一步步说明。
- **结束**：新同学按文档可 1 小时内跑通。
- **验收**：按文档从零拉起成功。

39) 死链与未用代码清理（可选）
- **开始**：移除不再使用的旧配置项、硬编码密钥。
- **结束**：lint 通过，启动无警告。
- **验收**：`frontend build` 与后端启动日志更干净。

40) 端到端回归脚本
- **开始**：在根新增 `test_full_system.sh`（或 Python 脚本）串联：登录 → start → analyze → 校验 Supabase 表。
- **结束**：一键回归。
- **验收**：本地与 Space 运行输出均为成功。



