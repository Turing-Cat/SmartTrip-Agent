const nodeContracts = {
  normalize: {
    number: '01', title: '标准化需求', code: 'normalize_requirement',
    summary: '把用户的自然语言偏好和节奏整理成稳定的领域输入；目的地保持原值。',
    reads: 'requirement · provider', writes: 'requirement（规范化后）',
    why: '后面的模型和规则必须使用同一套词汇，否则“轻松”“悠闲”等近义表达会产生不同结果。',
  },
  weather: {
    number: '02', title: '提前收集天气', code: 'collect_weather',
    summary: '按旅行日期取得天气覆盖；当前适配器不支持时明确记为空。',
    reads: 'requirement · travel_data_provider', writes: 'weather_coverage?',
    why: '先把日期对应的天气交给规划模型，能减少生成后才发现户外活动撞上恶劣天气的返工。',
  },
  generate: {
    number: '03', title: '生成候选计划', code: 'generate_plan',
    summary: '规划 Provider 生成结构化日程；真实模式使用 DeepSeek，Demo 模式使用固定适配器。',
    reads: 'requirement · provider · weather_coverage?', writes: 'plan · check_plan · revision_attempts = 0',
    why: '结构化计划才能被代码逐项检查；展示版和核验版分开，首尾日排版不会改变检查证据。',
  },
  'core-checks': {
    number: '04', title: '执行核心检查', code: 'run_budget_checks',
    summary: '用确定性规则检查预算、节奏、偏好覆盖和首尾日时间。',
    reads: 'requirement · check_plan', writes: 'checks（核心检查）',
    why: '不能让生成计划的模型自己宣布“我通过了”。可计算约束由代码独立裁判，结论更稳定。',
  },
  'travel-data': {
    number: '05', title: '收集旅行事实', code: 'collect_travel_data',
    summary: '旅行数据 Provider 补充外部事实；真实模式使用高德，Demo 或无 Provider 时能力不同。',
    reads: 'requirement · check_plan · travel_data_provider · weather_coverage?', writes: 'travel_data?',
    why: '模型擅长组织方案，不应凭空证明地点存在、当天开放或距离合理。事实交给外部数据源。',
  },
  'data-checks': {
    number: '06', title: '核验外部事实', code: 'run_travel_data_checks',
    summary: '重新执行核心检查；有旅行数据时，再追加逐日天气和营业状态核验。',
    reads: 'requirement · check_plan · travel_data?', writes: 'checks（覆盖核心检查；有数据时追加事实检查）',
    why: '外部数据可能只覆盖部分日期或地点；缺失时给 advisory，而不是把“不知道”写成“已通过”。',
  },
  routes: {
    number: '07', title: '复核关键路线', code: 'review_routes',
    summary: '有 Route Tool 时复核关键行程段；只有产生路线结论时才追加，没有工具则跳过。',
    reads: 'route_tool · check_plan · requirement · checks', writes: 'checks?（有路线结论时追加）',
    why: '查询每两个活动既浪费配额又容易匹配错同名地点；聚焦关键长途段，保留事实与判断的边界。',
  },
  revise: {
    number: '08', title: '修订候选计划', code: 'revise_plan',
    summary: '把未通过项交给规划 Provider 修订，然后回到核心检查。',
    reads: 'checks · requirement · check_plan · provider · weather_coverage? · revision_attempts', writes: 'plan · check_plan · revision_attempts + 1',
    why: '修订必须重新走检查，不能直接把失败标记改成成功；三次上限避免模型陷入无限循环。',
  },
  finalize: {
    number: '09', title: '汇总结果', code: 'finalize',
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
      <p class="beginner-tip">后面的 9 个节点，只是把这 4 步拆细了，不是另一套逻辑。</p>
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
      <p class="beginner-tip">天气、高德地点、路线工具，都是帮质检员“取证”的材料，不是第二套产品。</p>
    `,
  },
  example: {
    kicker: 'STEP 04 · 例子',
    heading: '成都 4 天会怎样走',
    nextLabel: '看完整 9 节点流程 →',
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
