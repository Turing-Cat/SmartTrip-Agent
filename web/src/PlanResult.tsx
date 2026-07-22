import { downloadMarkdown, type PlanningResponse } from './planning'
import { ItinerarySpatialDiagram } from './ItinerarySpatialDiagram'

type PlanResultProps = {
  result: PlanningResponse
  onCopySummary: (summary: string) => void
}

const checkLabel: Record<string, string> = {
  passed: '通过',
  advisory: '提示',
  failed: '未通过',
}

const confidenceLabel: Record<string, string> = {
  evidence_backed: '有数据依据',
  estimated: '规则估算',
  fallback: '缺数回退',
}

function printPlan(filename: string) {
  const previousTitle = document.title
  const printableFilename = Array.from(filename, (character) => (
    character.charCodeAt(0) < 32 ? '-' : character
  )).join('')
  document.title = printableFilename.replace(/[<>:"/\\|?*]+/g, '-').replace(/\s+/g, '')

  try {
    window.print()
  } finally {
    document.title = previousTitle
  }
}

export function PlanResult({ result, onCopySummary }: PlanResultProps) {
  const { plan, requirement } = result
  const segment = plan.stay_segments[0]
  const estimate = plan.cost_estimate
  const intelligence = result.travel_intelligence
  const isRiskyCandidate = result.status === 'planning_failure' || result.risky_candidate
  const firstScheduledActivities = segment.days.flatMap((day) => {
    const firstActivity = day.time_blocks[0]?.activity
    return firstActivity ? [{ dayNumber: day.number, name: firstActivity.name }] : []
  })
  const mapPresentation = result.map_presentation
  const omittedPlaceNames = mapPresentation?.omitted_activity_names ?? []
  const fallbackPlaceNames = omittedPlaceNames.length > 0
    ? omittedPlaceNames
    : firstScheduledActivities.map((place) => place.name)
  const hasResolvedPlaces = Boolean(mapPresentation?.places.length)
  const mapLegendText = hasResolvedPlaces
    ? `${mapPresentation?.places.length ?? 0} 个已定位地点`
    : `${fallbackPlaceNames.length} 个待定位地点`
  const summary = [
    `${segment.travel_anchor} ${plan.day_count} 日${isRiskyCandidate ? '风险候选计划' : '旅行计划'}`,
    `${requirement.travelers} 人，预算 ${requirement.budget} 元`,
    `核验状态：${isRiskyCandidate ? '未通过必需检查' : '已完成核验'}`,
  ].join('\n')
  const pdfFilename = `${segment.travel_anchor}${plan.day_count}日${isRiskyCandidate ? '风险候选计划' : '旅行计划'}`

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
      <header className="plan-heading" aria-label="可视化行程册封面">
        <div>
          <p className="print-edition" aria-hidden="true">SMARTTRIP · 可视化行程册</p>
          <p className="result-kicker">
            {isRiskyCandidate ? '未通过必需检查' : '已完成核验'}
          </p>
          <h2>
            <span className="trip-destination">{segment.travel_anchor}</span>{' '}
            <span className="trip-day-count">{plan.day_count}</span>{' '}
            <span className="trip-title-suffix">日{isRiskyCandidate ? '风险候选计划' : '计划'}</span>
          </h2>
          <div className="meta-row">
            <span>{requirement.travelers} 人出行</span>
            <span>总预算 {requirement.budget} 元</span>
            <span>从 <time dateTime={requirement.start_date}>{requirement.start_date}</time> 出发</span>
            {requirement.preference_tags.map((tag) => (
              <span key={tag}>{tag}</span>
            ))}
          </div>
        </div>
        <div className="result-actions">
          <button className="primary-export-action" type="button" onClick={() => printPlan(pdfFilename)}>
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

      <section className="itinerary-map" aria-label="全程关键地点">
        <div className="map-heading">
          <div className="map-heading-copy">
            <p className="result-kicker">行程总览</p>
            <h3>全程关键地点</h3>
            <p className="map-caption">看看整趟旅程中的重要地点如何彼此相遇</p>
          </div>
          <div className="map-legend" aria-label="地图图例">
            {hasResolvedPlaces ? (
              <>
                <span><i className="map-sequence-swatch" aria-hidden="true" />{mapLegendText}</span>
                <span><i className="map-compass-swatch" aria-hidden="true" />方位示意</span>
              </>
            ) : (
              <span><i className="map-pending-swatch" aria-hidden="true" />{mapLegendText}</span>
            )}
          </div>
        </div>
        {hasResolvedPlaces && mapPresentation ? (
          <ItinerarySpatialDiagram presentation={mapPresentation} />
        ) : (
          <section className="spatial-place-fallback" aria-labelledby="key-place-list-title">
            <div>
              <p className="fallback-kicker">空间证据暂缺</p>
              <h4 id="key-place-list-title">关键地点列表</h4>
              <p>可靠坐标暂不可用，因此不绘制地点方位或连线；详细安排仍以每日行程卡片为准。</p>
            </div>
            <ol>
              {fallbackPlaceNames.map((name, index) => (
                <li key={`${index}-${name}`}><span>{index + 1}</span><strong>{name}</strong></li>
              ))}
            </ol>
          </section>
        )}
        {omittedPlaceNames.length > 0 ? (
          <p className="spatial-evidence-note" aria-label="地点坐标说明">
            以下地点因缺少可靠坐标，未绘入空间示意图：{omittedPlaceNames.join('、')}。
          </p>
        ) : null}
        <p className="spatial-diagram-caption">地点方位为视觉示意，不按距离比例；编号表示行程中的出现顺序，连线不代表真实道路或导航路线。</p>
      </section>

      <div className="result-layout">
        <div className="itinerary-list">
          <section className="plan-note" aria-label="偏好理解">
            <p className="result-kicker">偏好理解</p>
            <p>“{requirement.preferences_text}”</p>
            <p className="muted">已识别为：{requirement.preference_tags.join('、')}</p>
          </section>

          {intelligence && (intelligence.recommendations.length > 0 || intelligence.weather_forecasts.length > 0 || intelligence.weather_gaps.length > 0) ? (
            <section className="evidence-panel" aria-label="旅行情报来源">
              <p className="result-kicker">来源可核对</p>
              <h3>目的地研究与天气证据</h3>
              {intelligence.recommendations.length > 0 ? (
                <ul className="research-list">
                  {intelligence.recommendations.map((item) => (
                    <li key={`${item.name}-${item.sources[0]?.url ?? ''}`}>
                      <strong>{item.name}</strong>
                      <p>{item.reason}</p>
                      {item.sources.map((source) => (
                        <a key={source.url} href={source.url} target="_blank" rel="noreferrer">
                          {source.title} · {source.source_type === 'official' ? '官方来源' : '参考来源'}
                        </a>
                      ))}
                      {item.access_notice ? <p className="evidence-warning">出行提醒：{item.access_notice}</p> : null}
                    </li>
                  ))}
                </ul>
              ) : null}
              <div className="weather-evidence">
                {intelligence.weather_forecasts.map((forecast) => (
                  <p key={forecast.forecast_date}>
                    <strong>{forecast.forecast_date}</strong>：白天 {forecast.day_weather} {forecast.day_temperature}℃，夜间 {forecast.night_weather} {forecast.night_temperature}℃
                    {forecast.sources[0] ? <> · <a href={forecast.sources[0].url} target="_blank" rel="noreferrer">{forecast.sources[0].title}</a></> : null}
                  </p>
                ))}
                {intelligence.weather_gaps.map((gap) => (
                  <p className="evidence-warning" key={gap.forecast_date}>{gap.forecast_date}：{gap.reason}</p>
                ))}
              </div>
            </section>
          ) : null}

          {segment.days.map((day) => (
            <article className="day-card" key={day.number} aria-label={`第 ${day.number} 天行程`}>
              <header>
                <div>
                  <h3>
                    <span className="day-number" aria-hidden="true">D{day.number}</span>
                    <span className="day-title">第 {day.number} 天：{day.theme}</span>
                  </h3>
                  <p><time dateTime={day.calendar_date}>{day.calendar_date}</time> · 基准住宿区域：{segment.lodging_base}</p>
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
                      <div>
                        <span>{category.category}</span>
                        {category.calculation_basis ? <small>{category.calculation_basis}</small> : null}
                        {category.confidence ? <em>{confidenceLabel[category.confidence] ?? category.confidence}</em> : null}
                      </div>
                      <strong>{category.low}-{category.high} 元</strong>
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
