const { createShapeId, toRichText } = await import('tldraw')

const id = (name) => createShapeId(`smarttrip-agent-${name}`)
const created = []

const geo = (name, x, y, w, h, text, options = {}) => {
  const shape = {
    id: id(name),
    type: 'geo',
    x,
    y,
    props: {
      geo: options.geo ?? 'rectangle',
      w,
      h,
      color: options.color ?? 'blue',
      fill: options.fill ?? 'semi',
      dash: options.dash ?? 'draw',
      size: options.size ?? 'm',
      font: options.font ?? 'draw',
      align: options.align ?? 'middle',
      verticalAlign: options.verticalAlign ?? 'middle',
      richText: toRichText(text),
    },
    meta: { smarttripAgentGraph: true },
  }
  created.push(shape.id)
  return shape
}

const textShape = (name, x, y, text, options = {}) => {
  const shape = {
    id: id(name),
    type: 'text',
    x,
    y,
    props: {
      color: options.color ?? 'black',
      size: options.size ?? 'm',
      font: options.font ?? 'draw',
      textAlign: options.textAlign ?? 'start',
      richText: toRichText(text),
    },
    meta: { smarttripAgentGraph: true },
  }
  created.push(shape.id)
  return shape
}

const shapes = [
  textShape('title', 40, 30, 'SmartTrip Planning Agent · LangGraph 全景图', { size: 'xl', color: 'blue' }),
  textShape('subtitle', 42, 105, '读图顺序：① 左侧看 State 里保存什么  →  ② 沿右侧箭头看 node 如何读写 State  →  ③ 红色回路看失败后如何自我修订（最多 3 次）', { size: 'm', color: 'grey' }),

  geo('state-header', 40, 220, 600, 130, '共享状态：PlanningWorkflowState\nTypedDict(total=False)：字段按执行进度逐步出现', { color: 'violet', fill: 'solid', size: 'l' }),
  geo('state-initial', 40, 390, 600, 400,
    'A. invoke() 初始注入\n\nrequirement: TravelRequirement\n  目的地 / 天数 / 人数 / 预算 / 偏好 / 节奏 / 日期 / 首尾时段\nprovider: PlanningProvider\ntravel_data_provider: TravelDataProvider | None\nroute_tool: RouteTool | None\n\n这些是整个 graph 的“依赖 + 用户约束”。',
    { color: 'blue', fill: 'semi', align: 'start', verticalAlign: 'start' }),
  geo('state-working', 40, 830, 600, 720,
    'B. 执行中逐步写入\n\nweather_coverage: WeatherCoverage | None\n  生成计划前可用的、带日期天气覆盖\n\ncheck_plan: StructuredTravelPlan\n  完整候选计划；日期已附加；所有规则与外部数据都检查它\n\nplan: StructuredTravelPlan\n  面向用户展示；在 check_plan 基础上保守约束首日抵达/末日返程\n\nchecks: tuple[CheckResult, ...]\n  每项 = name + status(passed/advisory/failed) + message\n\ntravel_data: TravelDataBundle | None\n  POI / 距离 / 天气 / 营业时间\n\nrevision_attempts: int（0 → 1 → 2 → 3）',
    { color: 'violet', fill: 'semi', align: 'start', verticalAlign: 'start' }),
  geo('state-result', 40, 1590, 600, 350,
    'C. finalize 写入最终产物\n\nresult: WorkflowResult\n  requirement + plan + check_summary + travel_data\n  status = success | planning_failure\n  revision_attempts + risky_candidate\n  manual_adjustment_suggestions\n\nrun_planning_workflow() 最后只返回 final_state["result"]。',
    { color: 'green', fill: 'semi', align: 'start', verticalAlign: 'start' }),
  geo('dual-plan-note', 40, 1980, 600, 260,
    '为什么同时有 check_plan 和 plan？\ncheck_plan 保留 provider 生成的完整日程，便于一致地核验预算、天气、营业时间与路线；plan 专门给用户看，首尾日会替换成可靠的抵达/返程缓冲。',
    { color: 'yellow', fill: 'solid', align: 'start', verticalAlign: 'start' }),

  textShape('flow-heading', 760, 205, '执行图（每个 node 返回一个 partial state，LangGraph 合并回共享 State）', { size: 'l', color: 'black' }),
  geo('start', 760, 350, 150, 100, 'START', { geo: 'ellipse', color: 'grey', fill: 'solid', size: 'l' }),
  geo('normalize', 1030, 300, 380, 210,
    '1 · normalize_requirement\n\n读：requirement, provider\n做：provider 解释偏好；失败则规则归一化；统一 pace\n写：requirement（规范化后）',
    { color: 'blue', fill: 'solid', align: 'start', verticalAlign: 'start' }),
  geo('weather', 1530, 300, 380, 210,
    '2 · collect_weather\n\n读：requirement, travel_data_provider\n做：若 provider 有 collect_weather() 则提前取逐日预报\n写：weather_coverage 或 None',
    { color: 'light-blue', fill: 'solid', align: 'start', verticalAlign: 'start' }),
  geo('generate', 2030, 280, 400, 250,
    '3 · generate_plan\n\n读：provider, requirement, weather_coverage\n做：生成候选 → date_plan() 附日期 → constrain_boundary_days()\n写：check_plan（完整候选）\n      plan（展示版）\n      revision_attempts = 0',
    { color: 'green', fill: 'solid', align: 'start', verticalAlign: 'start' }),
  geo('budget-decision', 2580, 275, 390, 270,
    '4 · run_budget_checks\n\n重算 4 个骨架检查：\n• 预算（唯一会 failed 的骨架项）\n• 节奏\n• 偏好覆盖\n• 首尾日时间\n\n写：checks（覆盖旧值）',
    { geo: 'diamond', color: 'orange', fill: 'solid', size: 'm' }),
  geo('collect-data', 3180, 290, 410, 240,
    '5 · collect_travel_data\n\n读：requirement, check_plan, provider, weather_coverage\n做：收集计划相关 POI / 餐厅 / 酒店 / 距离 / 天气 / 营业时间\n写：travel_data 或 None',
    { color: 'light-blue', fill: 'solid', align: 'start', verticalAlign: 'start' }),
  geo('travel-checks', 3180, 690, 410, 260,
    '6 · run_travel_data_checks\n\n先再次重算骨架 checks，再追加：\n• 天气：恶劣天气 × 户外活动\n• 营业时间：closed → failed；unknown → advisory\n\n写：checks（骨架 + 外部数据检查）',
    { color: 'orange', fill: 'solid', align: 'start', verticalAlign: 'start' }),
  geo('review-routes', 3170, 1080, 430, 300,
    '7 · review_routes\n\n最多挑 2 条“跨区/远郊/长途”等关键腿查证\n交通优先：自然风景用 transit，否则 driving\n> 4h → failed\n> 2h → advisory\n无 route_tool → 不改 State\n\n写：checks（可选追加路线项）',
    { geo: 'diamond', color: 'orange', fill: 'solid', size: 'm' }),
  geo('revise', 2540, 1090, 420, 280,
    '8 · revise_plan\n\n读：所有 failed message + requirement + check_plan + weather\n做：provider.revise_plan(...)；重新附日期与约束首尾日\n写：check_plan, plan\n      revision_attempts += 1\n\n随后回到预算检查，完整复检。',
    { color: 'red', fill: 'solid', align: 'start', verticalAlign: 'start' }),
  geo('finalize', 3180, 1530, 410, 300,
    '9 · finalize\n\n读：requirement, plan, checks, travel_data, attempts\n无 failed → status = success\n仍有 failed → planning_failure + risky_candidate=true\n按失败类型生成人工调整建议\n\n写：result: WorkflowResult',
    { color: 'green', fill: 'solid', align: 'start', verticalAlign: 'start' }),
  geo('end', 3760, 1620, 170, 110, 'END', { geo: 'ellipse', color: 'grey', fill: 'solid', size: 'l' }),

  geo('decision-budget-note', 2440, 660, 560, 180,
    '分支规则 A · _route_after_budget_checks\n预算 > 0 且“预算” failed 且 attempts < 3 → revise\n否则 → continue（预算缺失 budget≤0 不在这里反复修订）',
    { color: 'yellow', fill: 'semi', align: 'start', verticalAlign: 'start' }),
  geo('decision-travel-note', 3720, 1070, 510, 240,
    '分支规则 B · _route_after_travel_data_checks\n存在可修复 failed 且 attempts < 3 → revise\n否则 → finalize\n\n特殊点：budget≤0 时，预算失败本身不触发 revise；但天气/路线/营业时间失败仍可触发。',
    { color: 'yellow', fill: 'semi', align: 'start', verticalAlign: 'start' }),

  geo('legend', 780, 2300, 2810, 260,
    '状态与失败语义\n\npassed = 已验证满足约束      advisory = 风险提示，但不会阻断      failed = 阻断性问题，可触发 revise 或最终 planning_failure\n\n完整闭环：生成候选 → 先做无需外部数据的骨架检查 → 收集候选相关真实世界数据 → 天气/营业时间/路线复核 → 失败则带着具体 message 重写候选 → 最多 3 次后必须收敛到 finalize。\n_timed_node 只是统一记录每个 stage 的耗时；节点抛出的异常不会吞掉，会由 run_planning_workflow 记录后继续向上抛出。',
    { color: 'grey', fill: 'semi', align: 'start', verticalAlign: 'start', size: 'm' }),
]

const oldIds = editor.getCurrentPageShapes()
  .filter((shape) => shape.meta?.smarttripAgentGraph)
  .map((shape) => shape.id)
if (oldIds.length) editor.deleteShapes(oldIds)
editor.createShapes(shapes)

const arrows = []
const connect = (name, from, to, label, options = {}) => {
  const arrow = helpers.createArrowBetweenShapes(id(from), id(to), {
    richText: toRichText(label),
    color: options.color ?? 'black',
    size: options.size ?? 'm',
    dash: options.dash ?? 'draw',
    bend: options.bend ?? 0,
  })
  editor.updateShape({ id: arrow, type: 'arrow', meta: { smarttripAgentGraph: true, edgeName: name } })
  arrows.push(arrow)
}

connect('start-normalize', 'start', 'normalize', 'initial state')
connect('normalize-weather', 'normalize', 'weather', 'requirement')
connect('weather-generate', 'weather', 'generate', 'weather_coverage')
connect('generate-budget', 'generate', 'budget-decision', 'plan + check_plan')
connect('budget-continue', 'budget-decision', 'collect-data', 'continue：否则')
connect('collect-check', 'collect-data', 'travel-checks', 'travel_data | None')
connect('check-route', 'travel-checks', 'review-routes', 'checks')
connect('route-finalize', 'review-routes', 'finalize', 'finalize：无可修复失败 / 已达 3 次', { color: 'green' })
connect('finalize-end', 'finalize', 'end', 'result', { color: 'green' })
connect('budget-revise', 'budget-decision', 'revise', 'revise：预算 failed 且 attempts < 3', { color: 'red', bend: 170 })
connect('route-revise', 'review-routes', 'revise', 'revise：任一可修复 failed 且 attempts < 3', { color: 'red' })
connect('revise-budget', 'revise', 'budget-decision', 'attempt + 1；重新做全套检查', { color: 'red', bend: -170 })

editor.select(...created, ...arrows)
editor.zoomToSelection({ animation: { duration: 250 } })

return { createdShapes: created.length, createdArrows: arrows.length, ids: [...created, ...arrows] }
