const { PageRecordType, createShapeId, toRichText } = await import('tldraw')

const sid = (name) => createShapeId(`smarttrip-agent-${name}`)
const page1 = editor.getCurrentPageId()
const page2 = PageRecordType.createId('smarttrip-agent-state-and-rules')

editor.renamePage(page1, '01 · Agent 执行流程')
if (!editor.getPage(page2)) {
  editor.createPage({ id: page2, name: '02 · State 与规则' })
} else {
  editor.renamePage(page2, '02 · State 与规则')
}

// Page 1: keep only the executable graph, then reclaim the empty left column.
const flowShapeNames = [
  'flow-heading',
  'start',
  'normalize',
  'weather',
  'generate',
  'budget-decision',
  'collect-data',
  'travel-checks',
  'review-routes',
  'revise',
  'finalize',
  'end',
]
const flowNodeIds = flowShapeNames.map(sid).filter((shapeId) => editor.getShape(shapeId))
const flowArrowIds = editor.getCurrentPageShapes()
  .filter((shape) => shape.type === 'arrow' && shape.meta?.smarttripAgentGraph)
  .map((shape) => shape.id)
helpers.translateShapes([...flowNodeIds, ...flowArrowIds], -720, 0)

editor.updateShapes([
  {
    id: sid('title'),
    type: 'text',
    props: { richText: toRichText('01 · SmartTrip Agent 执行流程') },
  },
  {
    id: sid('subtitle'),
    type: 'text',
    props: { richText: toRichText('从 START 沿箭头阅读；红色连线是失败后的修订回路，最多执行 3 次。State 字段与分支细节见第 2 页。') },
  },
])

// Page 2: move explanatory material away from the executable graph.
const explanationNames = [
  'state-header',
  'state-initial',
  'state-working',
  'state-result',
  'dual-plan-note',
  'decision-budget-note',
  'decision-travel-note',
  'legend',
]
const explanationIds = explanationNames.map(sid).filter((shapeId) => editor.getShape(shapeId))
editor.moveShapesToPage(explanationIds, page2)
editor.setCurrentPage(page2)

const page2Title = sid('page2-title')
const page2Subtitle = sid('page2-subtitle')
if (!editor.getShape(page2Title)) {
  editor.createShapes([
    {
      id: page2Title,
      type: 'text',
      x: 40,
      y: 30,
      props: {
        color: 'violet',
        size: 'xl',
        font: 'draw',
        richText: toRichText('02 · State、分支规则与结果语义'),
      },
      meta: { smarttripAgentGraph: true },
    },
    {
      id: page2Subtitle,
      type: 'text',
      x: 42,
      y: 105,
      props: {
        color: 'grey',
        size: 'm',
        font: 'draw',
        richText: toRichText('这一页回答三个问题：State 里有什么？为什么有两个 plan？什么失败会进入 revise？'),
      },
      meta: { smarttripAgentGraph: true },
    },
  ])
}

const place = (name, x, y, props = {}) => {
  const shape = editor.getShape(sid(name))
  if (!shape) return
  editor.updateShape({ id: shape.id, type: shape.type, x, y, props })
}

place('state-header', 40, 210)
place('state-initial', 40, 380)
place('state-working', 700, 210)
place('state-result', 1360, 210)
place('dual-plan-note', 1360, 610)
place('decision-budget-note', 40, 1020, { w: 860, h: 230 })
place('decision-travel-note', 1040, 1020, { w: 860, h: 280 })
place('legend', 40, 1400, { w: 1860, h: 360 })

editor.select(page2Title, page2Subtitle, ...explanationIds)
editor.zoomToSelection({ animation: { duration: 250 } })

return {
  pages: editor.getPages().map((page) => ({ id: page.id, name: page.name })),
  page1ShapeCount: editor.getPageShapeIds(page1).size,
  page2ShapeCount: editor.getPageShapeIds(page2).size,
  currentPage: editor.getCurrentPage().name,
}
