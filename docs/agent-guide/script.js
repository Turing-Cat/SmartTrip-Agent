const nodeContracts = {
  normalize: {
    number: '01', title: '标准化需求', code: 'normalize_requirement',
    summary: '把用户的自然语言偏好和节奏整理成稳定的领域输入；目的地保持原值。',
    reads: 'requirement · provider', writes: 'requirement（规范化后）',
    why: '后面的模型和规则必须使用同一套词汇，否则“轻松”“悠闲”等近义表达会产生不同结果。',
  },
  'knowledge-retrieve': {
    number: '02', title: '检索目的地知识', code: 'retrieve_destination_knowledge',
    summary: '高德先解析省级地区；Qdrant 只从同地区且已审核的 Payload 中检索 Top-K。',
    reads: 'requirement · travel_data_provider · knowledge_retriever', writes: 'destination_knowledge_candidates',
    why: '向量库总能给出近邻。地区 metadata 必须先排除跨省资料，未覆盖地区不调用 Embedding。',
  },
  'knowledge-evaluate': {
    number: '03', title: '复核知识相关性', code: 'evaluate_knowledge_relevance',
    summary: 'DeepSeek 从地理合格候选中剔除同省其他城市或不符合本次偏好的资料。',
    reads: 'requirement · destination_knowledge_candidates · knowledge_relevance_evaluator', writes: 'destination_knowledge',
    why: '省级过滤只能证明候选在同一地区，不能证明它属于这座城市或适合本次旅行；判断失败时全部丢弃。',
  },
  'web-intelligence': {
    number: '04', title: '收集网页旅行情报', code: 'collect_web_intelligence',
    summary: 'Tavily 收集带来源的目的地推荐、精确日期天气与证据缺口。',
    reads: 'requirement · web_intelligence_provider', writes: 'web_intelligence · weather_coverage',
    why: '生成前先给模型可归因的候选知识；无日期、冲突或缺失的天气只能成为提示，不能成为通过。',
  },
  'planning-context': {
    number: '05', title: '准备规划上下文', code: 'prepare_planning_context',
    summary: '等待 RAG 与 Tavily 两个并行分支完成，把可用证据组装成同一份 Planning Context。',
    reads: 'destination_knowledge · web_intelligence', writes: 'planning_context',
    why: '本地审核知识、网页研究和天气有不同证据语义；先分别收集，再明确汇合，避免相互冒充。',
  },
  generate: {
    number: '06', title: '生成候选计划', code: 'generate_plan',
    summary: '规划 Provider 生成结构化日程；真实模式使用 DeepSeek，Demo 模式使用固定适配器。',
    reads: 'requirement · provider · planning_context', writes: 'plan · check_plan · revision_attempts = 0',
    why: '结构化计划才能被代码逐项检查；展示版和核验版分开，首尾日排版不会改变检查证据。',
  },
  'travel-data': {
    number: '07', title: '收集高德事实', code: 'collect_travel_data',
    summary: '高德核实地点并收集酒店、餐厅、消费参考、坐标与距离证据。',
    reads: 'requirement · check_plan · travel_data_provider · planning_context', writes: 'travel_data?',
    why: '模型擅长组织方案，不应凭空证明地点存在、当天开放或距离合理。事实交给外部数据源。',
  },
  costs: {
    number: '08', title: '计算费用范围', code: 'estimate_costs',
    summary: '代码根据人数、房间、晚数、餐数和可用消费证据计算五类费用。',
    reads: 'requirement · check_plan · travel_data?', writes: 'plan.cost_estimate · check_plan.cost_estimate',
    why: '生成计划的模型不能用自己写的费用证明预算通过；公式、回退和总额必须可重复验证。',
  },
  'core-checks': {
    number: '09', title: '执行核心检查', code: 'run_budget_checks',
    summary: '用确定性规则检查计算后的预算、节奏、偏好覆盖和首尾日时间。',
    reads: 'requirement · check_plan', writes: 'checks（核心检查）',
    why: '不能让生成计划的模型自己宣布“我通过了”。可计算约束由代码独立裁判，结论更稳定。',
  },
  'data-checks': {
    number: '10', title: '核验外部事实', code: 'run_travel_data_checks',
    summary: '在核心检查后追加逐日 Tavily 天气与营业状态核验。',
    reads: 'checks · check_plan · travel_data?', writes: 'checks（追加事实检查）',
    why: '外部数据可能只覆盖部分日期或地点；缺失时给 advisory，而不是把“不知道”写成“已通过”。',
  },
  routes: {
    number: '11', title: '复核关键路线', code: 'review_routes',
    summary: '有 Route Tool 时复核关键行程段；只有产生路线结论时才追加，没有工具则跳过。',
    reads: 'route_tool · check_plan · requirement · checks', writes: 'checks?（有路线结论时追加）',
    why: '查询每两个活动既浪费配额又容易匹配错同名地点；聚焦关键长途段，保留事实与判断的边界。',
  },
  revise: {
    number: '12', title: '修订候选计划', code: 'revise_plan',
    summary: '把未通过项交给规划 Provider 修订，然后重新收集高德事实并计算费用。',
    reads: 'checks · requirement · check_plan · provider · planning_context · revision_attempts', writes: 'plan · check_plan · revision_attempts + 1',
    why: '住宿区域或活动改变后，旧地点和价格证据会过期；三次上限避免模型陷入无限循环。',
  },
  finalize: {
    number: '13', title: '汇总结果', code: 'finalize',
    summary: '没有阻塞失败则成功；仍有失败则返回风险候选计划和人工调整建议。',
    reads: 'requirement · checks · plan · travel_data? · revision_attempts', writes: 'result: WorkflowResult',
    why: '“规划结果不满足约束”和“服务崩溃”是两件事。前者仍是一份有解释、可供修改的业务结果。',
  },
}

const beginnerSteps = {
  story: {
    kicker: 'STEP 01 · 主线',
    heading: '一句话记住全部',
    nextLabel: '下一步：两个角色',
    html: `
      <p class="beginner-lead">用户说想怎么玩 → 模型写一版行程草稿 → 代码检查合不合格 → 不行就改（最多 3 次）→ 行就给你看。</p>
      <ol class="beginner-flow" aria-label="极简流程">
        <li><strong>整理需求</strong><span>目的地、天数、预算、偏好</span></li>
        <li><strong>写草稿</strong><span>每天早/中/晚去哪</span></li>
        <li><strong>做检查</strong><span>预算、天气、距离等</span></li>
        <li><strong>出结果</strong><span>正式行程，或风险候选</span></li>
      </ol>
      <p class="beginner-tip">后面的 13 个节点，只是把这 4 步拆细了，不是另一套逻辑。</p>
    `,
  },
  roles: {
    kicker: 'STEP 02 · 角色',
    heading: '顾问写方案，质检员盖章',
    nextLabel: '下一步：图里有什么',
    html: `
      <div class="beginner-roles">
        <article>
          <span>顾问</span>
          <h4>大模型（DeepSeek）</h4>
          <p>根据你的需求写行程草稿：去哪、为什么去、怎么排天。</p>
        </article>
        <article>
          <span>质检员</span>
          <h4>确定性代码</h4>
          <p>独立判断预算是否超标、天气是否危险、关键路段是否太远。模型不能给自己盖“合格”章。</p>
        </article>
      </div>
      <p class="beginner-tip">LangGraph 更像厂长：规定先写草稿、再质检、不合格最多返工 3 次。它不是第三个会聊天的大脑。</p>
    `,
  },
  state: {
    kicker: 'STEP 03 · State',
    heading: '图维护的数据，先记 4 类',
    nextLabel: '下一步：走一遍例子',
    html: `
      <p class="beginner-lead">LangGraph 不维护聊天记录，只维护一张共享表（State）。初学者不必背 11 个字段名，先记这 4 类：</p>
      <div class="beginner-state-grid">
        <article><span>01</span><strong>你的需求</strong><p>去哪、几天、预算、偏好</p></article>
        <article><span>02</span><strong>当前草稿</strong><p>模型写出的结构化行程</p></article>
        <article><span>03</span><strong>检查结果</strong><p>通过 / 建议注意 / 失败</p></article>
        <article><span>04</span><strong>最终答案</strong><p>正式行程，或风险候选</p></article>
      </div>
      <p class="beginner-tip">Tavily 来源、高德地点与消费参考、路线工具，都是帮质检员“取证”的材料，不是第二套产品。</p>
    `,
  },
  example: {
    kicker: 'STEP 04 · 例子',
    heading: '成都 4 天会怎样走',
    nextLabel: '看完整 13 节点流程 →',
    html: `
      <ol class="beginner-example">
        <li><strong>你说</strong><span>成都 4 天，2 人，预算 4000，想吃小吃、看历史文化。</span></li>
        <li><strong>整理</strong><span>偏好变成「美食」「历史文化」；节奏统一成项目词汇。</span></li>
        <li><strong>写草稿</strong><span>模型排出每天早/中/晚的结构化活动。</span></li>
        <li><strong>检查</strong><span>若最低花费已超 4000，就要求修订；再查天气、距离、关键路线。</span></li>
        <li><strong>结果</strong><span>全过 → 正式行程；改 3 次仍不过 → 风险候选 + 调整建议。</span></li>
      </ol>
      <p class="beginner-tip">你现在已经能解释主线了。下面完整流程只是把「检查」拆成预算、事实、路线等更细的节点。</p>
    `,
  },
}

const beginnerOrder = ['story', 'roles', 'state', 'example']

const inspector = {
  number: document.querySelector('#inspector-number'),
  icon: document.querySelector('#inspector-icon'),
  code: document.querySelector('#inspector-code'),
  title: document.querySelector('#inspector-title'),
  summary: document.querySelector('#inspector-summary'),
  reads: document.querySelector('#inspector-reads'),
  writes: document.querySelector('#inspector-writes'),
  why: document.querySelector('#inspector-why'),
}

function selectNode(button) {
  const contract = nodeContracts[button.dataset.nodeId]
  if (!contract) return

  document.querySelectorAll('[data-node-id]').forEach((candidate) => {
    const selected = candidate === button
    candidate.classList.toggle('is-selected', selected)
    candidate.setAttribute('aria-pressed', String(selected))
  })

  inspector.number.textContent = `NODE ${contract.number}`
  inspector.icon.textContent = contract.number
  inspector.code.textContent = contract.code
  inspector.title.textContent = contract.title
  inspector.summary.textContent = contract.summary
  inspector.reads.textContent = contract.reads
  inspector.writes.textContent = contract.writes
  inspector.why.textContent = contract.why
}

document.querySelectorAll('[data-node-id]').forEach((button) => {
  button.addEventListener('click', () => selectNode(button))
})

const beginnerUi = {
  kicker: document.querySelector('#beginner-kicker'),
  heading: document.querySelector('#beginner-heading'),
  body: document.querySelector('#beginner-body'),
  prev: document.querySelector('.beginner-prev'),
  next: document.querySelector('.beginner-next'),
  steps: Array.from(document.querySelectorAll('[data-beginner-step]')),
}

function showBeginnerStep(stepId) {
  const step = beginnerSteps[stepId]
  if (!step || !beginnerUi.body) return

  const index = beginnerOrder.indexOf(stepId)
  beginnerUi.kicker.textContent = step.kicker
  beginnerUi.heading.textContent = step.heading
  beginnerUi.body.innerHTML = step.html
  beginnerUi.prev.disabled = index <= 0
  beginnerUi.next.textContent = step.nextLabel

  beginnerUi.steps.forEach((button) => {
    const selected = button.dataset.beginnerStep === stepId
    button.classList.toggle('is-selected', selected)
    button.setAttribute('aria-selected', String(selected))
  })

  beginnerUi.next.onclick = () => {
    if (index >= beginnerOrder.length - 1) {
      const graph = document.querySelector('#graph')
      if (graph) graph.scrollIntoView({ behavior: 'smooth', block: 'start' })
      return
    }
    showBeginnerStep(beginnerOrder[index + 1])
  }

  beginnerUi.prev.onclick = () => {
    if (index <= 0) return
    showBeginnerStep(beginnerOrder[index - 1])
  }
}

beginnerUi.steps.forEach((button) => {
  button.addEventListener('click', () => showBeginnerStep(button.dataset.beginnerStep))
})

if (beginnerUi.body) {
  showBeginnerStep('story')
}
