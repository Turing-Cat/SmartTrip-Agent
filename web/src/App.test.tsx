import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'
import { localIsoDate } from './calendar'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

Object.assign(navigator, { clipboard: { writeText: vi.fn() } })

function successfulPlan(destination = '成都') {
  return {
    status: 'success',
    requirement: {
      destination,
      days: 4,
      travelers: 2,
      budget: 6000,
      preferences_text: '美食和历史文化',
      preference_tags: ['美食', '历史文化'],
      pace: '轻松',
      start_date: '2026-07-15',
      arrival_window: null,
      departure_window: null,
    },
    plan: {
      day_count: 4,
      budget_estimate: '约 5200-5900 元',
      cost_estimate: {
        total_low: 5200,
        total_high: 5900,
        categories: [{ category: '住宿', low: 2200, high: 2500 }],
      },
      stay_segments: [
        {
          travel_anchor: destination,
          lodging_base: '春熙路/太古里或宽窄巷子周边',
          days: [
            {
              number: 1,
              theme: '城市初识与川菜体验',
              calendar_date: '2026-07-15',
              time_blocks: [
                {
                  name: '上午',
                  activity: {
                    name: '宽窄巷子',
                    kind: '历史文化',
                    rationale: '用轻松步行了解成都老街区。',
                  },
                  meal_suggestion: '在附近尝试担担面。',
                },
              ],
            },
          ],
        },
      ],
    },
    checks: [{ name: '预算', status: 'passed', message: '预算符合预期。' }],
    revision_attempts: 0,
    risky_candidate: false,
    manual_adjustment_suggestions: [],
    map_presentation: {
      places: [
        { day_number: 1, order: 1, name: '宽窄巷子', location: '104.08,30.66', motif: 'culture' },
        { day_number: 2, order: 2, name: '熊猫基地', location: '104.15,30.74', motif: 'nature' },
      ],
      omitted_activity_names: ['未解析地点'],
    },
    markdown: `# ${destination} 4 日智慧旅行计划`,
  }
}

function riskyPlan() {
  return {
    ...successfulPlan(),
    status: 'planning_failure',
    risky_candidate: true,
    checks: [{ name: '预算', status: 'failed', message: '确定超出预算。' }],
    manual_adjustment_suggestions: ['预算: 提高预算或减少付费活动。'],
    markdown: '# 成都 4 日规划未通过',
  }
}

test('traveler can generate a demo plan and see its title', async () => {
  const originalTitle = document.title
  const print = vi.spyOn(window, 'print').mockImplementation(() => {
    expect(document.title).toBe('成都4日旅行计划')
  })
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(
      JSON.stringify(successfulPlan()),
      { status: 200, headers: { 'Content-Type': 'application/json' } },
    ),
  )
  const user = userEvent.setup()

  render(<App />)
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(
    await screen.findByRole('heading', { name: '第 1 天：城市初识与川菜体验' }),
  ).toBeInTheDocument()
  expect(screen.getAllByText('宽窄巷子').length).toBeGreaterThanOrEqual(2)
  expect(screen.getByText((_, element) => (
    element?.tagName === 'P' &&
    element.textContent === '2026-07-15 · 基准住宿区域：春熙路/太古里或宽窄巷子周边'
  ))).toBeInTheDocument()
  expect(screen.getByText('费用估算')).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: '全程关键地点' })).toBeInTheDocument()
  expect(screen.getByLabelText('可视化行程册封面')).toBeInTheDocument()
  expect(screen.getByLabelText('第 1 天行程')).toBeInTheDocument()
  expect(screen.getByRole('img', { name: '全程关键地点空间示意图' })).toBeInTheDocument()
  expect(document.querySelector('img')).not.toBeInTheDocument()
  expect(screen.getByText('以下地点因缺少可靠坐标，未绘入空间示意图：未解析地点。')).toBeInTheDocument()
  expect(screen.getByText('地点方位为视觉示意，不按距离比例；编号表示行程中的出现顺序，连线不代表真实道路或导航路线。')).toBeInTheDocument()
  expect(document.querySelector('script[data-amap-sdk]')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: '全部' })).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: '第 1 天' })).not.toBeInTheDocument()
  expect(screen.getByText('预算通过')).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: '导出 PDF' }))
  expect(print).toHaveBeenCalledOnce()
  expect(document.title).toBe(originalTitle)
  expect(screen.getByRole('button', { name: '下载 Markdown' })).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: '复制计划摘要' }))
  expect(await screen.findByRole('status')).toHaveTextContent('计划摘要已复制。')
})

test('traveler does not see the internal travel-intelligence source panel', async () => {
  const plan = {
    ...successfulPlan(),
    travel_intelligence: {
      recommendations: [
        {
          name: '宽窄巷子',
          reason: '可了解成都老街区。',
          access_notice: null,
          sources: [
            {
              title: '成都文旅资料',
              url: 'https://example.com/chengdu',
              source_type: 'official',
            },
          ],
        },
      ],
      weather_forecasts: [],
      weather_gaps: [],
    },
  }
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(plan), { status: 200 }),
  )
  const user = userEvent.setup()

  render(<App />)
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(await screen.findByRole('heading', { name: '成都 4 日计划' })).toBeInTheDocument()
  expect(screen.queryByText('来源可核对')).not.toBeInTheDocument()
  expect(screen.queryByLabelText('旅行情报来源')).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: /成都文旅资料/ })).not.toBeInTheDocument()
})

test('traveler cannot submit a trip that starts before today', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch')
  const user = userEvent.setup()

  render(<App />)
  const startDate = screen.getByLabelText('行程第 1 天')
  await user.clear(startDate)
  await user.type(startDate, '2020-01-01')
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(await screen.findByRole('alert')).toHaveTextContent('出发日期不能早于今天')
  expect(startDate).toHaveAttribute('min', localIsoDate())
  expect(fetch).not.toHaveBeenCalled()
})

test('date picker refreshes its minimum when the local day rolls over', () => {
  vi.useFakeTimers()
  try {
    vi.setSystemTime(new Date(2026, 6, 16, 23, 59))
    render(<App />)
    const startDate = screen.getByLabelText('行程第 1 天')
    expect(startDate).toHaveAttribute('min', '2026-07-16')

    vi.setSystemTime(new Date(2026, 6, 17, 0, 1))
    fireEvent.focus(startDate)
    expect(startDate).toHaveAttribute('min', '2026-07-17')
  } finally {
    vi.useRealTimers()
  }
})

test('one resolved place keeps its motif and has no meaningless sequence connector', async () => {
  const plan = successfulPlan()
  plan.map_presentation.places = [plan.map_presentation.places[0]]
  plan.map_presentation.omitted_activity_names = []
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(plan), { status: 200 }),
  )
  const user = userEvent.setup()

  render(<App />)
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(await screen.findByRole('img', { name: '全程关键地点空间示意图' })).toBeInTheDocument()
  expect(screen.getByText('文化地点')).toBeInTheDocument()
  expect(screen.queryByLabelText('地点顺序连线')).not.toBeInTheDocument()
})

test('zero resolved places show a key-place list and keep omitted places in daily cards', async () => {
  const plan = successfulPlan()
  plan.map_presentation.places = []
  plan.map_presentation.omitted_activity_names = ['宽窄巷子']
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(plan), { status: 200 }),
  )
  const user = userEvent.setup()

  render(<App />)
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(await screen.findByRole('heading', { name: '关键地点列表' })).toBeInTheDocument()
  expect(screen.queryByRole('img', { name: '全程关键地点空间示意图' })).not.toBeInTheDocument()
  expect(screen.getAllByText('宽窄巷子')).toHaveLength(2)
  expect(screen.getByText('以下地点因缺少可靠坐标，未绘入空间示意图：宽窄巷子。')).toBeInTheDocument()
})

test('risky candidate warning stays before a zero-place fallback', async () => {
  const plan = riskyPlan()
  plan.map_presentation.places = []
  plan.map_presentation.omitted_activity_names = ['宽窄巷子']
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(plan), { status: 200 }),
  )
  const user = userEvent.setup()

  render(<App />)
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  const warning = await screen.findByRole('alert')
  const fallback = screen.getByRole('heading', { name: '关键地点列表' })
  expect(warning.compareDocumentPosition(fallback) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
})

test('traveler can correct a broad region to a base city and resubmit', async () => {
  vi.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          detail: [
            {
              msg: '请输入具体基准城市，例如“拉萨”。',
            },
          ],
        }),
        { status: 422, headers: { 'Content-Type': 'application/json' } },
      ),
    )
    .mockResolvedValueOnce(
      new Response(JSON.stringify(successfulPlan('拉萨')), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )
  const user = userEvent.setup()

  render(<App />)
  const destination = screen.getByLabelText('目的地')
  const startDate = screen.getByLabelText('行程第 1 天')
  await user.clear(destination)
  await user.type(destination, '西藏')
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(globalThis.fetch).toHaveBeenCalledWith(
    '/api/plans',
    expect.objectContaining({
      body: expect.stringContaining('"start_date"'),
    }),
  )

  expect(await screen.findByRole('alert')).toHaveTextContent(
    '请输入具体基准城市，例如“拉萨”。',
  )
  expect(destination).toHaveValue('西藏')
  expect(startDate).toHaveValue(localIsoDate())

  await user.clear(destination)
  await user.type(destination, '拉萨')
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(
    await screen.findByRole('heading', { name: '拉萨 4 日计划' }),
  ).toBeInTheDocument()
  expect(globalThis.fetch).toHaveBeenCalledTimes(2)
})

test('traveler sees progress while one request is active and can retry after a service error', async () => {
  let resolveRequest: ((response: Response) => void) | undefined
  vi.spyOn(globalThis, 'fetch').mockImplementationOnce(
    () =>
      new Promise<Response>((resolve) => {
        resolveRequest = resolve
      }),
  ).mockResolvedValueOnce(
    new Response(
      JSON.stringify({
        error: {
          code: 'provider_error',
          message: '旅行服务暂时不可用，请稍后手动重试。',
        },
      }),
      { status: 502, headers: { 'Content-Type': 'application/json' } },
    ),
  )
  const user = userEvent.setup()

  render(<App />)
  const submit = screen.getByRole('button', { name: '生成并核验计划' })
  await user.click(submit)

  expect(screen.getByText('正在生成候选行程')).toBeInTheDocument()
  expect(submit).toBeDisabled()

  resolveRequest?.(new Response(JSON.stringify(successfulPlan()), { status: 200 }))
  await screen.findByRole('heading', { name: '成都 4 日计划' })

  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))
  expect(await screen.findByRole('alert')).toHaveTextContent(
    '旅行服务暂时不可用，请稍后手动重试。',
  )
  expect(screen.getByRole('button', { name: '生成并核验计划' })).toBeEnabled()
})

test('traveler sees a strongly marked risky candidate and can rerun after changing requirements', async () => {
  vi.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(new Response(JSON.stringify(riskyPlan()), { status: 200 }))
    .mockResolvedValueOnce(new Response(JSON.stringify(successfulPlan()), { status: 200 }))
  const user = userEvent.setup()

  render(<App />)
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(await screen.findByRole('alert')).toHaveTextContent('风险候选计划')
  expect(screen.getByText('确定超出预算。')).toBeInTheDocument()
  expect(screen.getByText('预算: 提高预算或减少付费活动。')).toBeInTheDocument()
  expect(screen.queryByText('已完成核验')).not.toBeInTheDocument()

  const budget = screen.getByLabelText('总预算（元）')
  await user.clear(budget)
  await user.type(budget, '6000')
  await user.click(screen.getByRole('button', { name: '生成并核验计划' }))

  expect(await screen.findByText('已完成核验')).toBeInTheDocument()
})
