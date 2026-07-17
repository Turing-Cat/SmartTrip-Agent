import { useState } from 'react'
import type { FormEvent } from 'react'
import { localIsoDate } from './calendar'
import { PlanResult } from './PlanResult'
import {
  PlanningRequestError,
  requestPlan,
  type PlanningResponse,
} from './planning'
import './App.css'

function App() {
  const [result, setResult] = useState<PlanningResponse | null>(null)
  const [isPlanning, setIsPlanning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function copySummary(summary: string) {
    try {
      await navigator.clipboard.writeText(summary)
      setNotice('计划摘要已复制。')
    } catch {
      setNotice('浏览器未允许复制，请手动选择摘要内容。')
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const startDate = String(form.get('start_date'))
    if (startDate && startDate < localIsoDate()) {
      setError('出发日期不能早于今天，请重新选择。')
      return
    }
    if (!event.currentTarget.checkValidity()) {
      event.currentTarget.reportValidity()
      return
    }

    setIsPlanning(true)
    setError(null)
    setResult(null)
    try {
      setResult(
        await requestPlan({
          destination: String(form.get('destination')),
          days: Number(form.get('days')),
          travelers: Number(form.get('travelers')),
          budget: Number(form.get('budget')),
          preferences_text: String(form.get('preferences_text')),
          pace: String(form.get('pace')),
          start_date: String(form.get('start_date')),
          arrival_window: String(form.get('arrival_window')) || null,
          departure_window: String(form.get('departure_window')) || null,
        }),
      )
    } catch (error) {
      setError(
        error instanceof PlanningRequestError
          ? error.message
          : '暂时无法生成计划，请稍后再试。',
      )
    } finally {
      setIsPlanning(false)
    }
  }

  return (
    <main className="workbench">
      <header className="product-header">
        <a className="brand" href="#top" aria-label="SmartTrip 首页">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 48 48"><path d="M24 5a12 12 0 0 0-12 12c0 9 12 24 12 24s12-15 12-24A12 12 0 0 0 24 5Zm0 17a5 5 0 1 1 0-10 5 5 0 0 1 0 10Z" /></svg>
          </span>
          <span><strong>SmartTrip</strong><small>TRAVEL PLANNER</small></span>
        </a>
        <div className="header-actions">
          <a className="guide-entry" href="/agent-guide">这个 Agent 如何工作？</a>
          <p className="header-note"><span aria-hidden="true">●</span> 规划服务在线 · 结果自动核验</p>
        </div>
      </header>

      <section className="hero" id="top" aria-labelledby="hero-title">
        <div className="hero-copy">
          <p className="eyebrow">SMART TRAVEL WORKBENCH</p>
          <h1 id="hero-title">从一个目的地，得到<br /><em>一份可执行的计划</em></h1>
          <p className="hero-intro">告诉我们你想去哪里。SmartTrip 会结合日期、预算、路线与偏好，整理出一份经得起现实核验的行程。</p>
          <div className="trust-row" aria-label="规划能力">
            <span>天气与路线核验</span><span>预算风险提示</span><span>偏好理解</span>
          </div>
        </div>
        <div className="hero-route-board" aria-hidden="true">
          <div className="route-board-top"><span>ITINERARY OVERVIEW</span><span>VERIFIED</span></div>
          <div className="route-board-map">
            <span className="route-grid" />
            <svg viewBox="0 0 560 230" preserveAspectRatio="none">
              <path className="route-line" d="M48 176 C112 176 109 67 190 68 S274 181 350 141 S427 49 510 73" />
            </svg>
            <span className="route-stop route-stop-one">1</span>
            <span className="route-stop route-stop-two">2</span>
            <span className="route-stop route-stop-three">3</span>
            <span className="route-stop route-stop-four">4</span>
          </div>
          <div className="route-board-stats"><span><strong>DATE</strong>旅行日期</span><span><strong>PLACE</strong>关键地点</span><span><strong>CHECK</strong>计划核验</span></div>
        </div>
      </section>

      <div className="workspace-grid">
        <section className="requirements" aria-labelledby="requirements-title">
          <div className="section-heading">
            <span className="section-icon" aria-hidden="true">✦</span>
            <div><p>TRIP REQUIREMENTS</p><h2 id="requirements-title">旅行需求</h2></div>
          </div>
          {error ? (
            <p className="form-error" role="alert">
              {error}
            </p>
          ) : null}
          <form noValidate onSubmit={handleSubmit}>
            <label>
              <span>想去哪里？</span>
              <input aria-label="目的地" name="destination" defaultValue="成都" placeholder="例如：成都、拉萨、喀什" required />
            </label>
            <div className="field-pair">
              <label>
                <span>旅行天数</span>
                <input name="days" type="number" min="1" defaultValue="4" required />
              </label>
              <label>
                <span>同行人数</span>
                <input name="travelers" type="number" min="1" defaultValue="2" required />
              </label>
            </div>
            <label>
              <span>行程第 1 天</span>
              <input
                aria-label="行程第 1 天"
                name="start_date"
                type="date"
                min={localIsoDate()}
                defaultValue={localIsoDate()}
                onFocus={(event) => { event.currentTarget.min = localIsoDate() }}
                required
              />
              <small className="field-hint">只能选择今天或未来日期</small>
            </label>
            <div className="field-pair">
              <label>
                <span>抵达时段 <small>可选</small></span>
                <select name="arrival_window" defaultValue="">
                  <option value="">未确定</option>
                  <option value="上午">上午</option>
                  <option value="下午">下午</option>
                  <option value="晚上">晚上</option>
                </select>
              </label>
              <label>
                <span>离开时段 <small>可选</small></span>
                <select name="departure_window" defaultValue="">
                  <option value="">未确定</option>
                  <option value="上午">上午</option>
                  <option value="下午">下午</option>
                  <option value="晚上">晚上</option>
                </select>
              </label>
            </div>
            <label>
              <span>总预算 <small>人民币 / 元</small></span>
              <input aria-label="总预算（元）" name="budget" type="number" min="1" defaultValue="6000" required />
            </label>
            <label>
              <span>这趟旅行，你在意什么？</span>
              <textarea
                name="preferences_text"
                defaultValue="美食和历史文化"
                required
              />
            </label>
            <label>
              <span>喜欢怎样的节奏？</span>
              <select name="pace" defaultValue="轻松">
                <option value="轻松">轻松</option>
                <option value="标准">标准</option>
                <option value="紧凑">紧凑</option>
              </select>
            </label>
            <button type="submit" disabled={isPlanning}>
              <span>{isPlanning ? '正在生成行程…' : '生成并核验计划'}</span>
              <span aria-hidden="true">→</span>
            </button>
            <p className="form-footnote">不会代订或付款，你始终掌握最终决定。</p>
          </form>
        </section>

        <div className="result" aria-live="polite">
          {notice ? <p className="copy-notice" role="status">{notice}</p> : null}
          {isPlanning ? (
            <section className="planning-progress" aria-label="正在生成旅行计划">
              <div className="material-loader" aria-hidden="true" />
              <p className="result-kicker">正在规划</p><h2>正在生成候选行程</h2>
              <p>正在调用旅行规划与旅行数据服务，随后统一完成日期、预算与行程核验。</p>
              <ol>
                <li>整理旅行需求</li>
                <li>生成候选行程</li>
                <li>查询天气与地点数据</li>
                <li>核验预算、距离与偏好</li>
              </ol>
            </section>
          ) : result ? (
            <PlanResult result={result} onCopySummary={copySummary} />
          ) : (
            <section className="empty-result">
              <div className="empty-illustration" aria-hidden="true">
                <span className="empty-map-line" /><span className="empty-map-pin">●</span><span className="empty-map-card">D1</span>
              </div>
              <p className="result-kicker">READY TO PLAN</p>
              <h2>你的行程将在这里呈现</h2>
              <p>填写左侧需求，我们会生成地图、每日安排、费用估算和核验结果。</p>
            </section>
          )}
        </div>
      </div>
    </main>
  )
}

export default App
