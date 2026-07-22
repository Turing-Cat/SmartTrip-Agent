export type PlanningResponse = {
  status: 'success' | 'planning_failure'
  requirement: {
    destination: string
    days: number
    travelers: number
    budget: number
    preferences_text: string
    preference_tags: string[]
    pace: string
    start_date: string
    arrival_window: '上午' | '下午' | '晚上' | null
    departure_window: '上午' | '下午' | '晚上' | null
  }
  plan: {
    day_count: number
    budget_estimate: string
    cost_estimate: {
      total_low: number
      total_high: number
      categories: Array<{
        category: string
        low: number
        high: number
        calculation_basis: string
        evidence_source: string
        confidence: 'evidence_backed' | 'estimated' | 'fallback'
      }>
    } | null
    stay_segments: Array<{
      travel_anchor: string
      lodging_base: string
      days: Array<{
        number: number
        theme: string
        calendar_date: string
        time_blocks: Array<{
          name: string
          activity: { name: string; kind: string; rationale: string }
          meal_suggestion: string | null
        }>
      }>
    }>
  }
  checks: Array<{ name: string; status: string; message: string }>
  revision_attempts: number
  risky_candidate: boolean
  manual_adjustment_suggestions: string[]
  map_presentation: {
    places: Array<{
      day_number: number
      order: number
      name: string
      location: string
      motif: 'culture' | 'urban_landmark' | 'mountain' | 'water' | 'nature' | 'generic'
    }>
    omitted_activity_names: string[]
  } | null
  travel_intelligence: {
    recommendations: Array<{
      name: string
      reason: string
      access_notice: string | null
      sources: Array<{
        title: string
        url: string
        excerpt: string
        retrieved_at: string
        published_at: string | null
        source_type: 'official' | 'institution' | 'editorial' | 'other'
      }>
    }>
    weather_forecasts: Array<{
      forecast_date: string
      day_weather: string
      night_weather: string
      day_temperature: string
      night_temperature: string
      report_time: string
      sources: Array<{
        title: string
        url: string
        excerpt: string
        retrieved_at: string
        published_at: string | null
        source_type: 'official' | 'institution' | 'editorial' | 'other'
      }>
    }>
    weather_gaps: Array<{ forecast_date: string; reason: string }>
  } | null
  markdown: string
}

export class PlanningRequestError extends Error {}

export async function requestPlan(request: {
  destination: string
  days: number
  travelers: number
  budget: number
  preferences_text: string
  pace: string
  start_date: string
  arrival_window: string | null
  departure_window: string | null
}): Promise<PlanningResponse> {
  const response = await fetch('/api/plans', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
  const body: unknown = await response.json()

  if (!response.ok) {
    throw new PlanningRequestError(planningErrorMessage(body, response.status))
  }

  return body as PlanningResponse
}

function planningErrorMessage(body: unknown, status: number): string {
  if (typeof body !== 'object' || body === null) {
    return `请求未能完成（HTTP ${status}）。`
  }

  if (
    'error' in body &&
    typeof body.error === 'object' &&
    body.error !== null &&
    'message' in body.error &&
    typeof body.error.message === 'string'
  ) {
    return body.error.message
  }

  if (!('detail' in body)) {
    return `请求未能完成（HTTP ${status}）。`
  }
  const { detail } = body
  if (typeof detail === 'string') {
    return detail
  }
  if (Array.isArray(detail)) {
    const firstMessage = detail.find(
      (item): item is { msg: string } =>
        typeof item === 'object' && item !== null && 'msg' in item && typeof item.msg === 'string',
    )
    if (firstMessage) {
      return firstMessage.msg
    }
  }

  return `请求未能完成（HTTP ${status}）。`
}

export function downloadMarkdown(markdown: string, destination: string): void {
  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${destination}-旅行计划.md`
  link.click()
  URL.revokeObjectURL(url)
}
