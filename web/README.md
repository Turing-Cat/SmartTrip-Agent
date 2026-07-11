# SmartTrip Web Client

React、TypeScript 和 Vite 构建的旅行规划工作台。浏览器提交专用 Planning Request，FastAPI 使用现有 Python Planning Workflow 生成并核验结构化行程，页面显示结果卡片并下载服务端生成的 Markdown。

本地启动、真实与 Demo 模式、Docker、测试、真实服务 smoke 和日志排查命令统一维护在项目根目录的 [运行手册](../docs/RUNBOOK.md)。

Vite 默认把 `/api` 代理到 `http://127.0.0.1:8000`；后端地址改变时，在启动前设置 `SMARTTRIP_API_PROXY`。真实 Provider 不会在失败后静默切换为 Demo。
