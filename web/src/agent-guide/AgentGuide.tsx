import { useState } from 'react'
import './AgentGuide.css'

type GraphNode = {
  id: string
  number: string
  title: string
  codeName: string
  kind: 'prepare' | 'plan' | 'check' | 'loop' | 'finish'
  summary: string
  reads: string
  writes: string
  why: string
}

const graphNodes: GraphNode[] = [
  {
    id: 'normalize', number: '01', title: '标准化需求', codeName: 'normalize_requirement', kind: 'prepare',
    summary: '把用户的自然语言偏好和节奏整理成稳定的领域输入；目的地保持原值。',
    reads: 'requirement · provider', writes: 'requirement（规范化后）',
    why: '后面的模型和规则必须使用同一套词汇，否则“轻松”“悠闲”等近义表达会产生不同结果。',
  },
  {
    id: 'weather', number: '02', title: '提前收集天气', codeName: 'collect_weather', kind: 'prepare',
    summary: '按旅行日期取得天气覆盖；当前适配器不支持时明确记为空。',
    reads: 'requirement · travel_data_provider', writes: 'weather_coverage?',
    why: '先把日期对应的天气给规划模型，能减少生成后才发现整天户外活动撞上恶劣天气的返工。',
  },
  {
    id: 'generate', number: '03', title: '生成候选计划', codeName: 'generate_plan', kind: 'plan',
    summary: '规划 Provider 生成结构化日程；真实模式使用 DeepSeek，Demo 模式使用固定适配器。',
    reads: 'requirement · provider · weather_coverage?', writes: 'plan · check_plan · revision_attempts = 0',
    why: '结构化计划才能被代码逐项检查；展示版和核验版分开，首尾日排版不会改变检查证据。',
  },
  {
    id: 'core-checks', number: '04', title: '执行核心检查', codeName: 'run_budget_checks', kind: 'check',
    summary: '用确定性规则检查预算、节奏、偏好覆盖和首尾日时间。',
    reads: 'requirement · check_plan', writes: 'checks（核心检查）',
    why: '不能让生成计划的模型自己宣布“我通过了”。可计算约束由代码独立裁判，结论更稳定。',
  },
  {
    id: 'travel-data', number: '05', title: '收集旅行事实', codeName: 'collect_travel_data', kind: 'prepare',
    summary: '旅行数据 Provider 补充外部事实；真实模式使用高德，Demo 或无 Provider 时能力不同。',
    reads: 'requirement · check_plan · travel_data_provider · weather_coverage?', writes: 'travel_data?',
    why: '模型擅长组织方案，不应凭空证明地点存在、当天开放或距离合理。事实交给外部数据源。',
  },
  {
    id: 'data-checks', number: '06', title: '核验外部事实', codeName: 'run_travel_data_checks', kind: 'check',
    summary: '重新执行核心检查；有旅行数据时，再追加逐日天气和营业状态核验。',
    reads: 'requirement · check_plan · travel_data?', writes: 'checks（覆盖核心检查；有数据时追加事实检查）',
    why: '外部数据可能只覆盖部分日期或地点；缺失时给 advisory，而不是把“不知道”写成“已通过”。',
  },
  {
    id: 'routes', number: '07', title: '复核关键路线', codeName: 'review_routes', kind: 'check',
    summary: '有 Route Tool 时复核关键行程段；只有产生路线结论时才追加，没有工具则跳过。',
    reads: 'route_tool · check_plan · requirement · checks', writes: 'checks?（有路线结论时追加）',
    why: '查询每两个活动既浪费配额又容易匹配错同名地点；聚焦关键长途段，保留事实与判断的边界。',
  },
  {
    id: 'revise', number: '08', title: '修订候选计划', codeName: 'revise_plan', kind: 'loop',
    summary: '把未通过项交给规划 Provider 修订，然后回到核心检查。',
    reads: 'checks · requirement · check_plan · provider · weather_coverage? · revision_attempts', writes: 'plan · check_plan · revision_attempts + 1',
    why: '修订必须重新走检查，不能直接把失败标记改成成功；三次上限避免模型陷入无限循环。',
  },
  {
    id: 'finalize', number: '09', title: '汇总结果', codeName: 'finalize', kind: 'finish',
    summary: '没有阻塞失败则成功；仍有失败则返回风险候选计划和人工调整建议。',
    reads: 'requirement · checks · plan · travel_data? · revision_attempts', writes: 'result: WorkflowResult',
    why: '“规划结果不满足约束”和“服务崩溃”是两件事。前者仍是一份有解释、可供修改的业务结果。',
  },
]

const rationales = [
  ['模型负责提案，代码负责裁判', '规划 Provider（真实模式为 DeepSeek）组织旅行体验；预算、日期、节奏等可计算条件由确定性规则检查，避免模型自我认证。'],
  ['先保存结构，再生成表达', '每天、时段、活动、费用和检查都是结构化数据，网页与 PDF 只是同一结果的不同呈现。'],
  ['事实不足就承认不足', '天气或地点证据缺失时使用“建议关注”，不伪造坐标，也不把未知状态包装成通过。'],
  ['失败也要成为可用结果', '三次修订后仍不满足约束，就明确展示风险候选与调整建议，而不是无限循环或静默换成演示数据。'],
]

const limitations = [
  { level: '体验', title: '页面进度不是真实节点事件', body: '当前 API 是同步请求。工作台显示的是解释性阶段，不是 LangGraph 的实时流式 trace。', next: '下一步：增加后端事件流或持久化运行记录。' },
  { level: '范围', title: '只支持一个住宿基地', body: '数据模型预留了 Stay Segment，但当前工作流仍要求恰好一个 Segment，不适合跨区域多晚迁移。', next: '下一步：实现多基地分段与明确的 Transfer Day。' },
  { level: '知识', title: 'RAG 尚未进入在线规划链路', body: 'Markdown 已可通过 ModelScope Embedding 写入 Qdrant，但生成计划时还没有调用知识检索接口。', next: '下一步：在生成前检索 Top-K，并保留来源与实时核验。' },
  { level: '证据', title: '外部数据仍可能缺失', body: '高德可能没有营业时间、坐标含糊或天气未覆盖全部日期；此时只能给建议，无法完成强核验。', next: '下一步：扩展权威数据源并显示证据覆盖率。' },
  { level: '路线', title: '不是导航级路线规划', body: '系统只复核影响可行性的关键路线，不生成逐段公交换乘、实时拥堵或转向导航。', next: '下一步：先补全路线证据模型，再决定是否扩展到导航。' },
  { level: '部署', title: '还不是公开互联网服务', body: '当前适合本地作品演示；匿名访问的限流、配额、账号与滥用防护仍未实现。', next: '下一步：公开部署前补齐成本和安全边界。' },
]

function NodeIcon({ kind }: { kind: GraphNode['kind'] }) {
  const paths = {
    prepare: <><path d="M6 8h12M6 12h8M6 16h10" /><circle cx="18" cy="12" r="2" /></>,
    plan: <><path d="M5 18 8 6l8-2 3 3-2 8-12 3Z" /><path d="m13 7 4 4M8 15l5-5" /></>,
    check: <><path d="M5 12.5 9 16l10-10" /><path d="M19 12v7H5V5h9" /></>,
    loop: <><path d="M18 8a7 7 0 1 0 1 7" /><path d="m18 4 .2 4-4-.2" /></>,
    finish: <><circle cx="12" cy="12" r="8" /><path d="m8.5 12 2.5 2.5 5-6" /></>,
  }
  return <svg viewBox="0 0 24 24" aria-hidden="true">{paths[kind]}</svg>
}

export function AgentGuide() {
  const [selectedId, setSelectedId] = useState(graphNodes[0].id)
  const selectedNode = graphNodes.find((node) => node.id === selectedId) ?? graphNodes[0]

  return (
    <main className="agent-guide">
      <header className="guide-nav">
        <a className="guide-brand" href="/" aria-label="返回 SmartTrip 旅行规划工作台">
          <span className="guide-brand-mark">S</span>
          <span><strong>SmartTrip</strong><small>AGENT EXPLAINED</small></span>
        </a>
        <nav aria-label="页面导航">
          <a href="#graph">处理过程</a><a href="#rationale">设计理由</a><a href="#limitations">现存问题</a>
          <a className="guide-nav-cta" href="/">体验规划器 <span aria-hidden="true">↗</span></a>
        </nav>
      </header>

      <section className="guide-hero" aria-labelledby="guide-title">
        <div className="guide-hero-copy">
          <p className="guide-kicker"><span>LANGGRAPH TRAVEL AGENT</span><span className="guide-kicker-line" /></p>
          <h1 id="guide-title">它先规划，<br /><em>再证明这份计划站得住。</em></h1>
          <p className="guide-lede">SmartTrip 把一句“我想去哪里”变成按天可读的旅行方案，再用预算、天气、偏好、营业与关键路线事实独立核验。它不是一个只会输出漂亮文字的聊天框。</p>
          <div className="guide-boundaries" aria-label="产品能力边界">
            <span><i className="boundary-dot boundary-dot-yes" />生成结构化行程</span>
            <span><i className="boundary-dot boundary-dot-yes" />检查并有限修订</span>
            <span><i className="boundary-dot boundary-dot-no" />不负责订票、付款或导航</span>
          </div>
        </div>
        <div className="guide-hero-machine" aria-label="SmartTrip 的核心工作方式">
          <div className="machine-label"><span>一次 Planning Run</span><span>同步执行</span></div>
          <div className="machine-input"><small>用户输入</small><strong>成都 · 4 天 · ¥6,000</strong><span>“想看历史，也想吃得好”</span></div>
          <div className="machine-pulse" aria-hidden="true"><span /><span /><span /></div>
          <div className="machine-output"><small>系统输出</small><strong>结构化计划 + 核验结论</strong><span>成功，或诚实的风险候选</span></div>
        </div>
      </section>

      <section className="system-strip" aria-labelledby="system-title">
        <div className="strip-heading"><p>先看全局</p><h2 id="system-title">谁负责什么？</h2></div>
        <ol className="system-path">
          <li><span>01</span><div><strong>旅行者</strong><small>给出日期、预算与偏好</small></div></li>
          <li><span>02</span><div><strong>React + FastAPI</strong><small>校验请求，保护服务端密钥</small></div></li>
          <li className="system-path-focus"><span>03</span><div><strong>LangGraph</strong><small>编排生成、检查与修订</small></div></li>
          <li><span>04</span><div><strong>运行时适配器</strong><small>真实模式：DeepSeek + 高德；Demo 使用固定数据</small></div></li>
          <li><span>05</span><div><strong>旅行计划</strong><small>网页、PDF 与检查摘要</small></div></li>
        </ol>
      </section>

      <section className="graph-section" id="graph" aria-labelledby="graph-title">
        <div className="section-intro">
          <div><p className="guide-kicker">THE ACTUAL GRAPH</p><h2 id="graph-title">LangGraph 怎样处理一次请求？</h2></div>
          <p>下面对应 <code>backend/agent/workflow.py</code> 的真实节点。选择节点，查看它对工作流共享 State 的静态读写契约。</p>
        </div>

        <div className="graph-workbench">
          <div className="graph-canvas" aria-label="LangGraph 节点流程">
            <p className="graph-static-note" role="note"><strong>静态架构说明</strong>用于理解节点职责，不是当前请求的实时运行轨迹。</p>
            <div className="graph-legend"><span><i className="legend-plan" />生成</span><span><i className="legend-check" />核验</span><span><i className="legend-loop" />修订回路</span></div>
            <p className="graph-scroll-hint">横向滑动查看全部节点 →</p>
            <ol className="graph-mainline">
              {graphNodes.filter((node) => node.kind !== 'loop').map((node, index) => (
                <li key={node.id} className={`graph-node-wrap graph-node-${node.kind}`}>
                  <button
                    className={`graph-node ${selectedId === node.id ? 'is-selected' : ''}`}
                    type="button"
                    aria-label={`${node.number} ${node.title}，查看 State 变化`}
                    aria-pressed={selectedId === node.id}
                    onClick={() => setSelectedId(node.id)}
                  >
                    <span className="graph-node-top"><span>{node.number}</span><NodeIcon kind={node.kind} /></span>
                    <strong>{node.title}</strong><code>{node.codeName}</code>
                  </button>
                  {index < 7 ? <span className="graph-arrow" aria-hidden="true">→</span> : null}
                </li>
              ))}
            </ol>
            <div className="revision-rail">
              <div className="revision-trigger revision-trigger-budget"><strong>预算 &gt; 0、检查失败且修订 &lt; 3 次？</strong><span>是 ↓ · 否 → 收集事实</span></div>
              <button
                className={`revision-node ${selectedId === 'revise' ? 'is-selected' : ''}`}
                type="button"
                aria-label="08 修订候选计划，查看 State 变化"
                aria-pressed={selectedId === 'revise'}
                onClick={() => setSelectedId('revise')}
              >
                <span><NodeIcon kind="loop" />08</span><strong>修订候选计划</strong><code>revise_plan</code>
              </button>
              <div className="revision-trigger revision-trigger-facts"><strong>可修订失败且修订 &lt; 3 次？</strong><span>是 ↓ · 否 → 汇总结果</span></div>
              <div className="revision-return"><span>最多修订 3 次</span><strong>重新回到核心检查</strong><i aria-hidden="true">↰</i></div>
            </div>
            <p className="graph-note"><strong>两条出口：</strong>没有阻塞失败 → <code>success</code>；存在不可修订的阻塞失败，或达到三次上限后仍失败 → <code>planning_failure</code>，保留风险候选与人工调整建议。</p>
          </div>

          <aside className="state-inspector" aria-live="polite">
            <div className="inspector-head"><span>STATE INSPECTOR</span><span className="inspector-status">NODE {selectedNode.number}</span></div>
            <div className="inspector-title"><span className={`inspector-icon inspector-${selectedNode.kind}`}><NodeIcon kind={selectedNode.kind} /></span><div><small>{selectedNode.codeName}</small><h3>{selectedNode.title}</h3></div></div>
            <p className="inspector-summary">{selectedNode.summary}</p>
            <dl>
              <div><dt>读取 State</dt><dd>{selectedNode.reads}</dd></div>
              <div><dt>写回 State</dt><dd>{selectedNode.writes}</dd></div>
            </dl>
            <div className="inspector-why"><span>为什么需要它？</span><p>{selectedNode.why}</p></div>
          </aside>
        </div>
      </section>

      <section className="rationale-section" id="rationale" aria-labelledby="rationale-title">
        <div className="section-intro section-intro-light">
          <div><p className="guide-kicker">DESIGN LOGIC</p><h2 id="rationale-title">为什么这样设计？</h2></div>
          <p>核心原则不是“让模型做更多”，而是让每种能力只对它能证明的事情负责。</p>
        </div>
        <div className="rationale-grid">
          {rationales.map(([title, body], index) => <article key={title}><span>0{index + 1}</span><h3>{title}</h3><p>{body}</p></article>)}
        </div>
        <blockquote><span>设计底线</span><p>一个无法证明安全、可行或完整的计划，仍可以被展示；但必须被叫作“风险候选”，不能假装核验成功。</p></blockquote>
      </section>

      <section className="limitations-section" id="limitations" aria-labelledby="limitations-title">
        <div className="section-intro">
          <div><p className="guide-kicker">HONEST GAPS</p><h2 id="limitations-title">当前设计还缺什么？</h2></div>
          <p>这是一个可演示、可学习的第一版 Agent，不是已经完成的商业旅行平台。以下限制会真实影响体验或可信度。</p>
        </div>
        <div className="limitations-grid">
          {limitations.map((item, index) => (
            <article key={item.title}>
              <div className="limitation-meta"><span>{item.level}</span><small>{String(index + 1).padStart(2, '0')}</small></div>
              <h3>{item.title}</h3><p>{item.body}</p><strong>{item.next}</strong>
            </article>
          ))}
        </div>
      </section>

      <section className="guide-summary" aria-label="一句话总结">
        <p>一句话带走</p><h2>SmartTrip 的价值不在“生成一份行程”，<br />而在“让生成、事实与裁判彼此分开”。</h2>
        <div><span>真实流程以代码为准</span><code>backend/agent/workflow.py</code><a href="/">打开旅行规划器 →</a></div>
      </section>

      <footer className="guide-footer"><span>SmartTrip Agent · Project explainer</span><span>页面内容对应当前代码，而非未来路线图。</span></footer>
    </main>
  )
}
