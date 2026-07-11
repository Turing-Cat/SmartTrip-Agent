import { useState } from 'react'
import type { FormEvent } from 'react'
import { PlanResult } from './PlanResult'
import {
  PlanningRequestError,
  requestPlan,
  type PlanningResponse,
} from './planning'
import './App.css'

const initialStartDate = new Date().toISOString().slice(0, 10)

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
    setIsPlanning(true)
    setError(null)
    setResult(null)
    try {
      const form = new FormData(event.currentTarget)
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
        <p className="eyebrow">SmartTrip 旅行规划 Agent</p>
        <h1>旅行规划工作台</h1>
        <p>把旅行需求整理成经过现实条件核验的行程。</p>
      </header>

      <div className="workspace-grid">
        <section className="requirements" aria-labelledby="requirements-title">
          <h2 id="requirements-title">旅行需求</h2>
          {error ? (
            <p className="form-error" role="alert">
              {error}
            </p>
          ) : null}
          <form onSubmit={handleSubmit}>
            <label>
              目的地
              <input name="destination" defaultValue="成都" required />
            </label>
            <div className="field-pair">
              <label>
                天数
                <input name="days" type="number" min="1" defaultValue="4" required />
              </label>
              <label>
                人数
                <input name="travelers" type="number" min="1" defaultValue="2" required />
              </label>
            </div>
            <label>
              行程第 1 天
              <input name="start_date" type="date" defaultValue={initialStartDate} required />
            </label>
            <div className="field-pair">
              <label>
                抵达时间段（可选）
                <select name="arrival_window" defaultValue="">
                  <option value="">未确定</option>
                  <option value="上午">上午</option>
                  <option value="下午">下午</option>
                  <option value="晚上">晚上</option>
                </select>
              </label>
              <label>
                离开时间段（可选）
                <select name="departure_window" defaultValue="">
                  <option value="">未确定</option>
                  <option value="上午">上午</option>
                  <option value="下午">下午</option>
                  <option value="晚上">晚上</option>
                </select>
              </label>
            </div>
            <label>
              总预算（元）
              <input name="budget" type="number" min="1" defaultValue="6000" required />
            </label>
            <label>
              旅行偏好
              <textarea
                name="preferences_text"
                defaultValue="美食和历史文化"
                required
              />
            </label>
            <label>
              旅行节奏
              <select name="pace" defaultValue="轻松">
                <option value="轻松">轻松</option>
                <option value="标准">标准</option>
                <option value="紧凑">紧凑</option>
              </select>
            </label>
            <button type="submit" disabled={isPlanning}>
              {isPlanning ? '正在生成计划' : '生成并核验计划'}
            </button>
          </form>
        </section>

        <div className="result" aria-live="polite">
          {notice ? <p className="copy-notice" role="status">{notice}</p> : null}
          {isPlanning ? (
            <section className="planning-progress" aria-label="正在生成旅行计划">
              <p className="result-kicker">正在规划</p>
              <h2>正在生成候选行程</h2>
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
              <p className="result-kicker">等待生成</p>
              <h2>计划会显示在这里</h2>
              <p>提交左侧需求后，页面将展示后端返回的结构化结果。</p>
            </section>
          )}
        </div>
      </div>
    </main>
  )
}

export default App
