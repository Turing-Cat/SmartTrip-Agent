# SmartTrip Agent

SmartTrip Agent 是一个面向中国城市旅行的智能规划应用。它使用 LangGraph 编排规划、校验和修订流程，通过 Tavily 收集带来源的目的地与天气证据、DeepSeek 生成结构化行程，并用高德 Web Service 核实地点、消费参考、坐标和路线事实。

项目采用统一后端结构：

- `backend/agent`：Agent 工作流
- `backend/domain`：旅行规划领域模型与规则
- `backend/integrations`：DeepSeek、高德等外部服务适配器
- `backend/runtime`：一次 Planning Run 的组装与错误边界
- `backend/api`：FastAPI Planning API
- `backend/cli`：命令行入口与真实服务检查
- `web`：React 旅行规划工作台
- `data/knowledge`：RAG 目的地知识来源

## 快速开始

使用 Docker 运行真实模式：

```bash
cp .env.example .env
cp .env.qdrant.example .env.qdrant
# 在 .env 中填写 TAVILY_API_KEY、DEEPSEEK_API_KEY、AMAP_KEY 和 MODEL_SCOPE_API_KEY
./scripts/docker-build-run.sh
```

启动后访问 <http://127.0.0.1:8080>。

第一次了解项目时，可以直接用浏览器打开 [Agent 讲解页](docs/agent-guide/index.html)，无需启动 Docker 或 Web 服务。这份原生 HTML/CSS/JavaScript 页面用当前真实 LangGraph 节点说明 Agent 做什么、State 如何变化、为什么采用“生成—核验—有限修订”的设计，以及当前仍存在的产品和技术限制。

完整的本地开发、Demo、Docker、测试和故障排查命令见 [运行手册](docs/RUNBOOK.md)。建议第一次阅读项目时按照 [代码导览](docs/CODE-GUIDE.md) 的顺序进行；Agent 节点和 State 流程见 [Agent 工作流](docs/AGENT-WORKFLOW.md)。

## 核心文档

- [旅行规划基础](docs/TRAVEL-PLANNING-101.md)：产品领域和核心子系统
- [代码导览](docs/CODE-GUIDE.md)：代码阅读顺序与测试地图
- [设计决策](docs/DECISIONS.md)：架构选择、原因和经验
- [知识库说明](data/knowledge/README.md)：旅游指南来源与文件清单
