# SmartTrip Web Client

React、TypeScript 和 Vite 构建的旅行规划工作台。浏览器提交专用 Planning Request，FastAPI 使用现有 Python Planning Workflow 生成并核验结构化行程，页面显示结果卡片并下载服务端生成的 Markdown。

Planning API 默认以 Real Mode 运行，并从项目根目录的 `.env` 读取 `DEEPSEEK_*` 和 `AMAP_*` 配置。开发时先在项目根目录启动它：

```bash
uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

再启动 Web Client：

```bash
cd web
npm run dev
```

默认地址是 `http://localhost:5173`，Vite 会把 `/api` 请求代理到 `http://127.0.0.1:8000`。如果该端口被占用，可以通过 `SMARTTRIP_API_PROXY` 指定其他 Planning API 地址。

离线演示必须由开发者显式选择 Demo Mode：

```bash
SMARTTRIP_MODE=demo uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

真实 Provider 不会在失败后切换为 Demo。可在默认测试之外，主动运行一次真实集成 smoke：

```bash
uv run python -m smarttrip_agent.api.smoke --destination 成都 --days 3
```

## 单服务 Docker

生产镜像会先构建 React，再让 FastAPI 从同一来源提供页面、`/assets` 和 `/api`。构建并以显式 Demo Mode 启动：

```bash
docker build -t smarttrip-agent:local .
docker run --rm -p 8000:8000 -e SMARTTRIP_MODE=demo smarttrip-agent:local
```

真实模式不应把密钥写进镜像或浏览器；通过运行时环境变量传入 `DEEPSEEK_API_KEY`、`AMAP_KEY` 与可选覆盖项。

验证命令：

```bash
npm test
npm run build
npm run lint
npm run test:e2e
```
