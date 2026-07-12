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
```

地图是可选展示能力。开发模式下，在 `web/.env.local` 设置独立的浏览器 Key：

```dotenv
VITE_AMAP_MAP_KEY=你的_高德_JS_API_密钥
```

若使用 `scripts/docker-build-run.sh`，也把同一个 `VITE_AMAP_MAP_KEY` 写入根目录 `.env`；脚本读取它并只作为公开的前端构建参数使用。

同时在根目录 `.env` 设置与该浏览器 Key 配对的安全码：

```dotenv
AMAP_JS_SECURITY_CODE=你的_高德_JS_API_安全密钥
```

不要把服务器的 `AMAP_KEY` 放进 `web/.env.local`。浏览器 Key 应在高德控制台限制允许访问的域名；安全码只由 FastAPI 的同源代理读取，不会编译进前端。

## 2. 本地启动 Web 工作台

开发时需要两个终端：一个后端、一个前端。后端默认是 **真实模式**，会读取根目录 `.env`。

终端 A：

```bash
uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

终端 B：

```bash
cd web
npm run dev
```

打开 `http://127.0.0.1:5173` 使用工作台；后端 OpenAPI 文档在 `http://127.0.0.1:8000/docs`。

只想进行稳定的离线演示时，显式选择 Demo 模式启动后端：

```bash
SMARTTRIP_MODE=demo uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

真实模式缺失密钥、外部服务失败或超时会直接返回服务错误，不会自动改用 Demo 数据。

## 3. 直接运行命令行 Agent

用真实 DeepSeek 和高德服务交互收集需求并生成计划：

```bash
uv run python main.py --demo none --provider deepseek --travel-data amap
```

运行内置离线场景，不需要密钥：

```bash
uv run python main.py --demo chengdu
uv run python main.py --demo shanghai
uv run python main.py --demo difficult
```

## 4. 构建与运行 Docker

日常本地使用可以在项目根目录执行一键脚本。它会读取根目录 `.env`，校验 DeepSeek、高德 Web Service、高德 JS API Key 和 JS 安全密钥，构建镜像，替换同名旧容器并在后台启动：

```bash
./scripts/docker-build-run.sh
```

启动后打开 `http://127.0.0.1:8000`，查看运行日志使用 `docker logs -f smarttrip-agent`。可以通过 `SMARTTRIP_HOST_PORT`、`SMARTTRIP_IMAGE_NAME`、`SMARTTRIP_CONTAINER_NAME` 和 `SMARTTRIP_ENV_FILE` 覆盖默认端口、镜像名、容器名和环境文件，例如：

```bash
SMARTTRIP_HOST_PORT=8080 ./scripts/docker-build-run.sh
```

下面的手动命令用于理解或排查脚本背后的两个阶段。

Docker 镜像会构建前端，并由同一个 FastAPI 进程提供页面和 `/api`。需要地图时，把高德 JavaScript API 浏览器 Key 作为公开构建参数传入：

```bash
docker build --build-arg AMAP_BROWSER_ID=你的_高德_JS_API_密钥 -t smarttrip-agent:local .
```

不需要地图时可以省略 `--build-arg AMAP_BROWSER_ID=...`。这里必须使用浏览器 Key，不能使用服务器的 `AMAP_KEY`；浏览器 Key 会进入前端产物，应在高德控制台配置域名限制。与它配对的 `AMAP_JS_SECURITY_CODE` 继续通过下面的 `--env-file .env` 在运行时注入后端。

修改 Python、前端或 Dockerfile 后，必须重新执行这条构建命令；仅重启旧容器不会带入新的代码。

以离线 Demo 模式运行：

```bash
docker run --rm -p 8000:8000 -e SMARTTRIP_MODE=demo smarttrip-agent:local
```

以真实模式运行，并在运行时注入根目录的密钥配置：

```bash
docker run --rm -p 8000:8000 --env-file .env smarttrip-agent:local
```

浏览器打开 `http://127.0.0.1:8000`。不要把 `.env` 复制进镜像或提交到 Git。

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
uv run python -m smarttrip_agent.api.smoke --destination 成都 --days 3
```

主动验证高德路线工具（同样会调用真实高德服务）：

```bash
uv run python -m smarttrip_agent.route_smoke --origin 宽窄巷子 --destination 人民公园 --context 成都 --mode driving
```

## 6. 看日志与排查慢请求

默认 `INFO` 日志会记录 API 生命周期、Agent 每个阶段耗时、DeepSeek 响应耗时和每次高德请求耗时：

```bash
SMARTTRIP_LOG_LEVEL=INFO uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

本地调试时，额外打印前端请求、Agent 状态和后端响应的 JSON 快照：

```bash
SMARTTRIP_LOG_PAYLOADS=1 uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

需要更多诊断信息时使用：

```bash
SMARTTRIP_LOG_LEVEL=DEBUG uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

改动 Python 后需要重启后端；改动 `.env` 后也需要重启。前端开发服务器通常会自动刷新页面，但改动 `web/.env.local` 后需要重新启动它。

## 7. 常见情况

- `Address already in use`：已有服务占用 8000 或 5173，先停止旧进程，或为 Uvicorn/Vite 指定其他端口。
- `configuration_error`：检查 `.env` 是否有 `DEEPSEEK_API_KEY` 和 `AMAP_KEY`，并确认 `SMARTTRIP_MODE=real`。
- 高德返回配额或限流错误：稍后重试；必要时在 `.env` 增大 `AMAP_REQUEST_INTERVAL_SECONDS`。
- Web 页面无法请求 API：确认后端正在 `127.0.0.1:8000` 运行；如果后端使用其他地址，在启动 Vite 前设置 `SMARTTRIP_API_PROXY`。
