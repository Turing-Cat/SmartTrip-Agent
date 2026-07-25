# SmartTrip 运行手册

这里是项目唯一的常用命令入口。无论要启动本地 Web、直接运行命令行、测试，还是构建 Docker，都从这里查。

## 1. 首次准备

在项目根目录执行：

```bash
uv sync
cd web && npm ci
```

根目录的 `.env` 是后端运行配置，也是一键 Docker 脚本的配置来源，不能提交真实密钥。第一次可以从示例创建：

```bash
cp .env.example .env
```

真实模式至少需要填写 `.env` 中的：

```dotenv
SMARTTRIP_MODE=real
DEEPSEEK_API_KEY=你的_DeepSeek_密钥
AMAP_KEY=你的_高德_Web_Service_密钥
TAVILY_API_KEY=你的_Tavily_密钥
MODEL_SCOPE_API_KEY=你的_ModelScope_密钥
```

`TAVILY_API_KEY` 只在后端用于目的地研究和日期天气搜索；`AMAP_KEY` 只在后端用于目的地区域解析、地点、酒店/餐厅参考、坐标和路线事实；`MODEL_SCOPE_API_KEY` 用于在线 RAG 查询向量和离线知识入库。前端空间图不加载高德 JavaScript SDK，也不接收任何 Provider 密钥；不要把这些密钥放进 `web/.env.local` 或前端构建变量。

## 2. 本地启动 Web 工作台

开发时需要两个终端：一个后端、一个前端。后端默认是 **真实模式**，会读取根目录 `.env`。

终端 A：

```bash
uv run uvicorn backend.api.app:create_app --factory
```

终端 B：

```bash
cd web
npm run dev
```

打开 `http://127.0.0.1:5173` 使用工作台；后端 OpenAPI 文档在 `http://127.0.0.1:8000/docs`。

只想进行稳定的离线演示时，显式选择 Demo 模式启动后端：

```bash
SMARTTRIP_MODE=demo uv run uvicorn backend.api.app:create_app --factory
```

真实模式缺失密钥、外部服务失败或超时会直接返回服务错误，不会自动改用 Demo 数据。

## 3. 直接运行命令行 Agent

用真实 DeepSeek 和高德服务交互收集需求并生成计划：

```bash
uv run python -m backend.cli --demo none --provider deepseek --travel-data amap --web-intelligence tavily
```

运行内置离线场景，不需要密钥：

```bash
uv run python -m backend.cli --demo chengdu
uv run python -m backend.cli --demo shanghai
uv run python -m backend.cli --demo difficult
```

## 4. 使用 Docker Compose 启动完整应用

日常本地使用可以在项目根目录执行一键脚本。它会校验 `.env` 中的 Tavily、DeepSeek 与高德密钥、`.env.qdrant` 中的 Qdrant 服务端与客户端密钥，然后构建并启动前端、后端和 Qdrant：

```bash
./scripts/docker-build-run.sh
```

如果 Docker Hub 偶发超时，一键脚本会间隔 4 秒、8 秒自动重试，最多执行 3 次。连续失败才会退出；此时应检查 Docker 的网络或代理，而不是修改前端代码。

启动后打开 `http://127.0.0.1:8080`，查看运行状态和日志：

```bash
docker compose ps
docker compose logs -f frontend backend qdrant
```

也可以直接使用 Compose；此时前端默认使用 8080，后端 OpenAPI 使用 8000：

```bash
docker compose up -d --build
```

打开 `http://127.0.0.1:8080` 使用应用，打开 `http://127.0.0.1:8000/docs` 查看后端 API。可以用环境变量覆盖宿主机端口，例如：

```bash
SMARTTRIP_WEB_PORT=3000 SMARTTRIP_API_PORT=9000 docker compose up -d --build
```

Compose 中各部分的职责是：

- `frontend`：Nginx 提供 React 静态文件，并把 `/api` 转发到 `backend`。
- `backend`：FastAPI 运行 Planning API；密钥只在这个服务端容器中。
- `qdrant`：保存向量及 Chunk payload，数据位于命名卷 `smarttrip_qdrant_storage`。
- SQLite：不是网络数据库服务，而是后端/入库工具共享的 `./data/runtime/knowledge-index.sqlite3` 文件。
- `knowledge-indexer`：按需执行的工具容器，不会随 `docker compose up` 自动调用付费 embedding API。

只想进行离线 Demo 时覆盖后端模式：

```bash
SMARTTRIP_MODE=demo docker compose up -d --build
```

停止服务但保留 Qdrant 和 SQLite 数据：

```bash
docker compose down
```

`docker compose down -v` 会删除 Qdrant 命名卷；SQLite 是宿主机绑定文件，不会被 `-v` 删除。不要把 `.env`、`.env.qdrant` 或 SQLite 运行文件复制进镜像或提交到 Git。

## 5. 测试与真实服务检查

运行 Python 全量测试：

```bash
uv run python -m unittest
```

运行前端单元测试、构建、静态检查和端到端测试：

```bash
cd web
npm test
npm run build
npm run lint
npm run test:e2e
```

主动验证一次真实 Planning API（不属于默认测试，消耗真实 API 配额）：

```bash
uv run python -m backend.cli.smoke --destination 成都 --days 3
```

主动验证高德路线工具（同样会调用真实高德服务）：

```bash
uv run python -m backend.cli.route_smoke --origin 宽窄巷子 --destination 人民公园 --context 成都 --mode driving
```

## 6. 看日志与排查慢请求

默认 `INFO` 日志会记录 API 生命周期、Agent 每个阶段耗时、Tavily 查询数量/覆盖摘要、DeepSeek 响应耗时和每次高德请求耗时，但不记录密钥、完整偏好或原始 Provider 响应：

```bash
SMARTTRIP_LOG_LEVEL=INFO uv run uvicorn backend.api.app:create_app --factory
```

本地调试时，额外打印前端请求、Agent 状态和后端响应的 JSON 快照：

```bash
SMARTTRIP_LOG_PAYLOADS=1 uv run uvicorn backend.api.app:create_app --factory
```

需要更多诊断信息时使用：

```bash
SMARTTRIP_LOG_LEVEL=DEBUG uv run uvicorn backend.api.app:create_app --factory
```

改动 Python 后需要重启后端；改动 `.env` 后也需要重启。前端开发服务器通常会自动刷新页面，但改动 `web/.env.local` 后需要重新启动它。

## 7. 常见情况

- `Address already in use`：已有服务占用 8000 或 5173，先停止旧进程，或为 Uvicorn/Vite 指定其他端口。
- `configuration_error`：检查 `.env` 是否有 `TAVILY_API_KEY`、`DEEPSEEK_API_KEY` 和 `AMAP_KEY`，并确认 `SMARTTRIP_MODE=real`。
- 高德返回配额或限流错误：稍后重试；必要时在 `.env` 增大 `AMAP_REQUEST_INTERVAL_SECONDS`。
- Web 页面无法请求 API：确认后端正在 `127.0.0.1:8000` 运行；如果后端使用其他地址，在启动 Vite 前设置 `SMARTTRIP_API_PROXY`。
- Docker 首次构建会下载基础镜像与 Python 依赖；后续构建复用本地镜像和 BuildKit 的 uv 缓存。一键脚本会自动重试最多 3 次短暂的镜像仓库或依赖下载失败；连续失败时检查 Docker 网络或代理。依赖层不会尝试安装尚未复制的本地项目。

## 目的地知识向量索引

第一次使用时创建本地配置，并把 `MODEL_SCOPE_API_KEY` 写入项目 `.env`：

```bash
cp .env.qdrant.example .env.qdrant
uv sync --group rag
```

启动 Qdrant，并通过工具容器只创建空 collection：

```bash
docker compose up -d qdrant
docker compose --profile tools run --rm knowledge-indexer --create-only
```

为新疆与西藏 Markdown 生成 ModelScope embedding 并写入 Qdrant：

```bash
docker compose --profile tools run --rm knowledge-indexer
```

如果现有 collection 是旧的 schema 1，普通入库会拒绝继续，避免缺少 `region_key` 的记录绕过在线硬过滤。使用下面的显式命令只删除并重建配置中的知识 collection；Markdown 仍是来源真相，SQLite manifest 会在成功入库后更新：

```bash
docker compose --profile tools run --rm knowledge-indexer --recreate
```

默认命令要求 `data/knowledge/新疆目的地特色知识库.md` 与 `data/knowledge/西藏目的地特色知识库.md` 已存在；如果知识文件来自本地研究、尚未提交，必须保留这两份文件，或在命令末尾显式传入一个或多个 Markdown 路径。每次入库会先替换这些来源原有的 Chunk，避免已删除或改名的章节残留：

```bash
docker compose --profile tools run --rm knowledge-indexer data/knowledge/我的知识库.md
```

成功输出应包含 `Indexed 36 destination knowledge chunks from 2 files.`。schema 2 Payload 的 `region_key` 用于在线省级硬过滤；Real API Mode 还需要 `.env` 中的 `MODEL_SCOPE_API_KEY` 和 `.env.qdrant` 中的 `QDRANT_API_KEY`。Web 管理界面位于 `http://127.0.0.1:6333/dashboard`。本地 Qdrant 使用 HTTP 但只绑定 loopback；若部署到其他机器或开放网络，必须更换 API Key、放在私有网络并启用 TLS。`docker compose down` 保留 named volume，`docker compose down -v` 会永久删除本地索引。

每个来源文档的 SHA-256、成功入库时间和 Chunk 数保存在本地 SQLite 文件 `data/runtime/knowledge-index.sqlite3`，该文件是可重建运行状态，不提交 Git。用下面的只读命令同时比较当前 Markdown、SQLite manifest 和 Qdrant 实际点数：

```bash
docker compose --profile tools run --rm knowledge-indexer --status
```

`current` 表示内容 hash 与 Chunk 数都一致；`not_indexed`、`source_changed` 或 `chunk_count_mismatch` 分别表示尚未成功入库、源文件入库后发生变化，或 Qdrant 点数与最后一次成功记录不符。
