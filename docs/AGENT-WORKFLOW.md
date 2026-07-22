# SmartTrip Agent 流程与 State

面向第一次接触项目的人，可以直接用浏览器打开 `docs/agent-guide/index.html`，无需启动 Web 服务。该静态页面用交互式节点与简单语言解释同一流程、设计理由和当前限制；本文继续作为开发者核对 State 与分支的紧凑参考。

这个 Agent 的目标是把旅行需求逐步变成经过检查的行程。`State` 是贯穿整次运行的
“工作记忆”：每个节点读取已有信息，再写入自己的处理结果，供后续节点使用。下图只
描述 `backend/agent/workflow.py` 中的 LangGraph Agent，不包含 Web UI、API 请求流程
或 Provider 内部实现。字段后的 `?` 表示该字段可能没有值。

```mermaid
flowchart TD
    START([开始])

    S0["初始化 Agent State<br/>requirement · provider<br/>web_intelligence_provider<br/>travel_data_provider? · route_tool?"]
    N1["标准化旅行需求<br/>覆盖 State: requirement"]
    N2["收集 Web Travel Intelligence<br/>写入 State: web_intelligence<br/>planning_context · weather_coverage"]
    N3["生成初版行程<br/>写入 State: plan, check_plan<br/>revision_attempts = 0"]
    N4["收集高德旅行事实<br/>写入 State: travel_data?"]
    N5["计算费用范围<br/>覆盖 plan/check_plan.cost_estimate"]
    N6["执行核心检查<br/>预算 / 节奏 / 偏好 / 首尾日<br/>写入 State: checks"]

    D1{"budget &gt; 0，预算存在阻塞失败<br/>并且 revision_attempts &lt; 3？"}
    N7["执行旅行数据检查<br/>追加 State: checks"]
    N8["复核关键路线<br/>有 route_tool 时追加 State: checks"]
    D2{"存在可修订的阻塞失败<br/>并且 revision_attempts &lt; 3？"}

    REV["修订行程<br/>覆盖 State: plan, check_plan<br/>revision_attempts 加 1"]
    FIN["汇总并写入 State: result<br/>无阻塞失败 → success<br/>仍有阻塞失败 → planning_failure<br/>标记风险并附人工调整建议"]
    END_NODE([结束])

    START --> S0 --> N1 --> N2 --> N3 --> N4 --> N5 --> N6 --> D1
    D1 -- 是 --> REV
    D1 -- 否 --> N7 --> N8 --> D2
    D2 -- 是 --> REV
    D2 -- 否 --> FIN --> END_NODE
    REV --> N4

    subgraph STATE[PlanningWorkflowState 状态结构]
        direction TB
        ST1["输入与依赖<br/>requirement · provider · web_intelligence_provider<br/>travel_data_provider? · route_tool?"]
        ST2["规划过程<br/>planning_context · web_intelligence · plan · check_plan<br/>checks · travel_data? · revision_attempts"]
        ST3["最终输出<br/>result: WorkflowResult"]
        ST1 --> ST2 --> ST3
    end

    S0 -. 初始化 .-> ST1
    N2 -. 更新 .-> ST2
    REV -. 更新 .-> ST2
    FIN -. 写入 .-> ST3

    classDef process fill:#EAF2FF,stroke:#3769A5,color:#172B4D;
    classDef decision fill:#FFF4D6,stroke:#B7791F,color:#5F370E;
    classDef state fill:#F3EEFF,stroke:#6B46C1,color:#322659;

    class S0,N1,N2,N3,N4,N5,N6,N7,N8,REV,FIN process;
    class D1,D2 decision;
    class ST1,ST2,ST3 state;
```

这里的 `check_plan` 是用于完整校验和修订的计划，`plan` 是应用首尾日边界约束后
用于最终展示的计划。Agent 的两个判断点共用同一个 `revision_attempts`，所以整次运行
最多修订 3 次，而不是每类检查各修订 3 次。

`web_intelligence_provider` 负责 Tavily 目的地与天气证据，`provider` 负责生成和修订计划，
`travel_data_provider` 负责高德地点、消费参考与距离事实，`route_tool` 负责路线复核，
`checks` 保存各阶段的检查结果。修订后回到高德收集与费用计算，而不是直接复用旧证据。
