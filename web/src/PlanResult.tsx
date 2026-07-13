import { downloadMarkdown, type PlanningResponse } from './planning'
import { ItineraryMap } from './ItineraryMap'

type PlanResultProps = {
  result: PlanningResponse
  onCopySummary: (summary: string) => void
}

const checkLabel: Record<string, string> = {
  passed: '通过',
  advisory: '提示',
  failed: '未通过',
}

export function PlanResult({ result, onCopySummary }: PlanResultProps) {
  const { plan, requirement } = result
  const segment = plan.stay_segments[0]
  const estimate = plan.cost_estimate
  const isRiskyCandidate = result.status === 'planning_failure' || result.risky_candidate
  const firstScheduledActivities = segment.days.flatMap((day) => {
    const firstActivity = day.time_blocks[0]?.activity
    return firstActivity ? [{ dayNumber: day.number, name: firstActivity.name }] : []
  })
  const summary = [
    `${segment.travel_anchor} ${plan.day_count} 日${isRiskyCandidate ? '风险候选计划' : '旅行计划'}`,
    `${requirement.travelers} 人，预算 ${requirement.budget} 元`,
    `核验状态：${isRiskyCandidate ? '未通过必需检查' : '已完成核验'}`,
  ].join('\n')

  return (
    <section
      className={`plan-result${isRiskyCandidate ? ' risky-plan-result' : ''}`}
      aria-label={isRiskyCandidate ? '风险候选计划结果' : '旅行计划结果'}
    >
      {isRiskyCandidate ? (
        <section className="risk-banner" role="alert">
          <p>风险候选计划</p>
          <h2>这份行程未通过必需检查</h2>
          <span>请根据失败检查调整左侧需求后重新生成。</span>
        </section>
      ) : null}
      <header className="plan-heading">
        <div>
          <p className="print-edition" aria-hidden="true">SMARTTRIP · 可视化行程册</p>
          <p className="result-kicker">
            {isRiskyCandidate ? '未通过必需检查' : '已完成核验'}
          </p>
          <h2>
            {segment.travel_anchor} {plan.day_count} 日{isRiskyCandidate ? '风险候选计划' : '计划'}
          </h2>
          <div className="meta-row">
            <span>{requirement.travelers} 人出行</span>
            <span>总预算 {requirement.budget} 元</span>
            <span>从 {requirement.start_date} 出发</span>
            {requirement.preference_tags.map((tag) => (
              <span key={tag}>{tag}</span>
            ))}
          </div>
        </div>
        <div className="result-actions">
          <button className="primary-export-action" type="button" onClick={() => window.print()}>
            导出 PDF
          </button>
          <button className="secondary-action icon-action" type="button" aria-label="复制计划摘要" onClick={() => onCopySummary(summary)}>
            复制摘要
          </button>
          <button className="secondary-action" type="button" onClick={() => downloadMarkdown(result.markdown, segment.travel_anchor)}>
            下载 Markdown
          </button>
        </div>
      </header>

      <section className="itinerary-map" aria-label="主要地点总览">
        <div className="map-heading">
          <div><p className="result-kicker">行程总览</p><h3>主要地点总览</h3></div>
          <p className="map-caption">按全程顺序展示主要景区与文化地标</p>
        </div>
        {result.map_presentation ? <ol className="map-place-list">{result.map_presentation.places.map((place) => <li key={`${place.day_number}-${place.order}`}><span>{place.order}</span><strong>{place.name}</strong><small>第 {place.day_number} 天</small></li>)}</ol> : <><p className="map-unavailable screen-only">当前计划没有可展示的主要地点；行程卡片仍保留完整安排。</p><ol className="print-place-list">{firstScheduledActivities.map((place) => <li key={place.dayNumber}><span>{place.dayNumber}</span><strong>{place.name}</strong><small>第 {place.dayNumber} 天首项安排</small></li>)}</ol></>}
        {result.map_presentation ? <ItineraryMap presentation={result.map_presentation} /> : null}
      </section>

      <div className="result-layout">
        <div className="itinerary-list">
          <section className="plan-note" aria-label="偏好理解">
            <p className="result-kicker">偏好理解</p>
            <p>“{requirement.preferences_text}”</p>
            <p className="muted">已识别为：{requirement.preference_tags.join('、')}</p>
          </section>

          {segment.days.map((day) => (
            <article className="day-card" key={day.number}>
              <header>
                <div>
                  <h3>
                    第 {day.number} 天：{day.theme}
                  </h3>
                  <p>{day.calendar_date} · 基准住宿区域：{segment.lodging_base}</p>
                </div>
              </header>
              <div className="time-blocks">
                {day.time_blocks.map((block) => (
                  <section className="time-block" key={block.name}>
                    <span className="time-name">{block.name}</span>
                    <div>
                      <p className="activity-name">{block.activity.name}</p>
                      <p className="activity-kind">{block.activity.kind}</p>
                      <p className="activity-rationale">{block.activity.rationale}</p>
                      {block.meal_suggestion ? (
                        <p className="meal-suggestion">用餐建议：{block.meal_suggestion}</p>
                      ) : null}
                    </div>
                  </section>
                ))}
              </div>
            </article>
          ))}
        </div>

        <aside className="plan-sidebar">
          <section className="summary-section">
            <h3>费用估算</h3>
            {estimate ? (
              <>
                <p className="cost-total">
                  {estimate.total_low}-{estimate.total_high} 元
                </p>
                <ul className="cost-list">
                  {estimate.categories.map((category) => (
                    <li key={category.category}>
                      <span>{category.category}</span>
                      <strong>
                        {category.low}-{category.high} 元
                      </strong>
                    </li>
                  ))}
                </ul>
              </>
            ) : (
              <p>{plan.budget_estimate}</p>
            )}
          </section>

          <section className="summary-section">
            <h3>核验摘要</h3>
            <ul className="check-list">
              {result.checks.map((check) => (
                <li className={`check-${check.status}`} key={check.name}>
                  <p>
                    {check.name}
                    {checkLabel[check.status] ?? check.status}
                  </p>
                  <span>{check.message}</span>
                </li>
              ))}
            </ul>
          </section>
          {isRiskyCandidate && result.manual_adjustment_suggestions.length > 0 ? (
            <section className="summary-section adjustment-section">
              <h3>调整建议</h3>
              <ul>
                {result.manual_adjustment_suggestions.map((suggestion) => (
                  <li key={suggestion}>{suggestion}</li>
                ))}
              </ul>
            </section>
          ) : null}
        </aside>
      </div>
      <footer className="print-footer" aria-hidden="true">
        <span>SmartTrip 旅行规划 Agent</span>
        <span>{isRiskyCandidate ? '风险候选计划 · 请先处理未通过项' : '经过规则核验的旅行计划'}</span>
      </footer>
    </section>
  )
}
