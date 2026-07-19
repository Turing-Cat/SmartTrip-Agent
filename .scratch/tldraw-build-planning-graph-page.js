const { PageRecordType, createShapeId, toRichText } = await import('tldraw')

const pageId = PageRecordType.createId('smarttrip-build-planning-graph')
if (!editor.getPage(pageId)) {
  editor.createPage({ id: pageId, name: '03 · build_planning_graph' })
} else {
  editor.renamePage(pageId, '03 · build_planning_graph')
}
editor.setCurrentPage(pageId)

const stale = editor.getCurrentPageShapes()
  .filter((shape) => shape.meta?.smarttripBuildGraphCode)
  .map((shape) => shape.id)
if (stale.length) editor.deleteShapes(stale)

const id = (name) => createShapeId(`smarttrip-build-graph-${name}`)
const meta = { smarttripBuildGraphCode: true }
const shapes = []

const box = (name, x, y, w, h, label, options = {}) => {
  shapes.push({
    id: id(name),
    type: 'geo',
    x,
    y,
    props: {
      geo: options.geo ?? 'rectangle',
      w,
      h,
      color: options.color ?? 'blue',
      fill: options.fill ?? 'solid',
      size: options.size ?? 'm',
      font: 'mono',
      align: options.align ?? 'middle',
      verticalAlign: 'middle',
      richText: toRichText(label),
    },
    meta,
  })
}

const text = (name, x, y, label, options = {}) => {
  shapes.push({
    id: id(name),
    type: 'text',
    x,
    y,
    props: {
      color: options.color ?? 'black',
      size: options.size ?? 'm',
      font: options.font ?? 'draw',
      richText: toRichText(label),
    },
    meta,
  })
}

text('title', 40, 30, '03 · build_planning_graph() 代码拓扑', { size: 'xl', color: 'blue' })
text('subtitle', 42, 105, '这一页只对应 graph.add_node / add_edge / add_conditional_edges；方框内上行为注册名，下行为实际 handler。', { color: 'grey' })

box('cache-note', 40, 180, 650, 140, '@lru_cache(maxsize=1)\n同一进程只构建并编译一次', { color: 'violet', fill: 'semi' })
box('state-note', 760, 180, 650, 140, 'StateGraph(PlanningWorkflowState)\n所有 node 共享同一 State schema', { color: 'violet', fill: 'semi' })
box('timer-note', 1480, 180, 760, 140, '_timed_node(name, handler)\n9 个 node 都先包一层耗时日志，再注册进 graph', { color: 'grey', fill: 'semi' })

box('start', 40, 460, 150, 100, 'START', { geo: 'ellipse', color: 'grey' })
box('normalize', 280, 420, 350, 180, 'normalize_requirement\n_normalize_requirement_node', { color: 'blue' })
box('weather', 730, 420, 350, 180, 'collect_weather\n_collect_weather_node', { color: 'light-blue' })
box('generate', 1180, 420, 350, 180, 'generate_plan\n_generate_plan_node', { color: 'green' })
box('budget', 1620, 390, 390, 240, 'run_budget_checks\n_run_budget_checks_node', { geo: 'diamond', color: 'orange' })
box('collect-data', 2130, 420, 380, 180, 'collect_travel_data\n_collect_travel_data_node', { color: 'light-blue' })
box('travel-checks', 2130, 750, 380, 180, 'run_travel_data_checks\n_run_travel_data_checks_node', { color: 'orange' })
box('review', 2100, 1050, 440, 250, 'review_routes\n_review_routes_node', { geo: 'diamond', color: 'orange' })
box('revise', 1510, 1070, 390, 210, 'revise_plan\n_revise_plan_node', { color: 'red' })
box('finalize', 2130, 1430, 380, 210, 'finalize\n_finalize_node', { color: 'green' })
box('end', 2630, 1480, 160, 110, 'END', { geo: 'ellipse', color: 'grey' })
box('compile-note', 40, 1430, 1200, 210, 'return graph.compile()\n\n把声明式的 node + edge 配置编译成可 invoke() 的 LangGraph runnable。', { color: 'violet', fill: 'semi', align: 'start' })

editor.createShapes(shapes)

const arrows = []
const connect = (from, to, label = '', options = {}) => {
  const arrow = helpers.createArrowBetweenShapes(id(from), id(to), {
    richText: toRichText(label),
    color: options.color ?? 'black',
    size: 'm',
    bend: options.bend ?? 0,
  })
  editor.updateShape({ id: arrow, type: 'arrow', meta })
  arrows.push(arrow)
}

connect('start', 'normalize')
connect('normalize', 'weather')
connect('weather', 'generate')
connect('generate', 'budget')
connect('budget', 'collect-data', 'continue')
connect('collect-data', 'travel-checks')
connect('travel-checks', 'review')
connect('review', 'finalize', 'finalize', { color: 'green' })
connect('finalize', 'end')
connect('budget', 'revise', 'revise', { color: 'red', bend: 150 })
connect('review', 'revise', 'revise', { color: 'red' })
connect('revise', 'budget', '重新检查', { color: 'red', bend: -150 })

editor.select(...shapes.map((shape) => shape.id), ...arrows)
editor.zoomToSelection({ animation: { duration: 250 } })

return {
  page: editor.getCurrentPage().name,
  shapes: shapes.length,
  arrows: arrows.length,
  pages: editor.getPages().map((page) => page.name),
}
