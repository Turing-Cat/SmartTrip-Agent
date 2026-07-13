import { expect, test, type Page } from '@playwright/test'

async function useSpatialFallback(
  page: Page,
  placeCount: 0 | 1,
) {
  await page.route('**/api/plans', async (route) => {
    const response = await route.fetch()
    const body = await response.json()
    const originalPlaces = body.map_presentation.places
    body.map_presentation.places = originalPlaces.slice(0, placeCount)
    if (placeCount === 1) {
      body.map_presentation.places[0].motif = 'culture'
    }
    body.map_presentation.overlays = []
    body.map_presentation.omitted_activity_names = placeCount === 0
      ? ['宽窄巷子', '成都大熊猫繁育研究基地']
      : ['成都大熊猫繁育研究基地']
    await route.fulfill({ response, json: body })
  })
}

test('desktop: a successful demo plan is readable and exportable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await expect(page.getByRole('heading', { name: '成都 4 日计划' })).toBeVisible()
  await expect(page.getByText('已完成核验')).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toBeVisible()
  await expect(page.getByRole('button', { name: '导出 PDF' })).toBeVisible()
  await expect(page.getByRole('button', { name: '复制计划摘要' })).toBeVisible()
  await expect(page.getByRole('button', { name: '下载 Markdown' })).toBeVisible()
  await expect(page.locator('body')).toHaveScreenshot('desktop-success.png', { fullPage: true })
})

test('desktop: PDF export has a dedicated visual itinerary layout', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  await page.getByRole('button', { name: '生成并核验计划' }).click()
  await expect(page.getByRole('heading', { name: '成都 4 日计划' })).toBeVisible()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('SMARTTRIP · 可视化行程册')).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toBeVisible()
  await expect(page.getByRole('button', { name: '导出 PDF' })).toBeHidden()
  await expect(page.locator('body')).toHaveScreenshot('desktop-print-itinerary.png', { fullPage: true })
})

test('mobile: a risky candidate is unmistakable and remains usable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  const budget = page.getByLabel('总预算（元）')
  await budget.fill('500')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await expect(page.getByRole('alert')).toContainText('风险候选计划')
  await expect(page.getByText('调整建议')).toBeVisible()
  await expect(page.getByRole('heading', { name: '成都 4 日风险候选计划' })).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expect(page.locator('body')).toHaveScreenshot('mobile-risky-candidate.png', { fullPage: true })
})

test('mobile: PDF export stays readable as a single-column itinerary', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  await page.getByRole('button', { name: '生成并核验计划' }).click()
  await expect(page.getByRole('heading', { name: '成都 4 日计划' })).toBeVisible()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('SMARTTRIP · 可视化行程册')).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expect(page.locator('body')).toHaveScreenshot('mobile-print-itinerary.png', { fullPage: true })
})

test('desktop print: one resolved place and an omitted-place note stay readable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await useSpatialFallback(page, 1)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('文化地点')).toBeVisible()
  await expect(page.getByLabel('地点坐标说明')).toBeVisible()
  await expect(page.getByLabel('地点顺序连线')).toHaveCount(0)
  await expect(page.locator('body')).toHaveScreenshot('desktop-print-one-place-fallback.png', { fullPage: true })
})

test('desktop print: zero resolved places use the key-place list', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await useSpatialFallback(page, 0)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByRole('heading', { name: '关键地点列表' })).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toHaveCount(0)
  await expect(page.locator('body')).toHaveScreenshot('desktop-print-zero-place-fallback.png', { fullPage: true })
})

test('mobile print: one resolved place and an omitted-place note stay readable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await useSpatialFallback(page, 1)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('文化地点')).toBeVisible()
  await expect(page.getByLabel('地点坐标说明')).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expect(page.locator('body')).toHaveScreenshot('mobile-print-one-place-fallback.png', { fullPage: true })
})

test('mobile print: risky zero-place fallback stays after the warning', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await useSpatialFallback(page, 0)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill('2026-07-15')
  await page.getByLabel('总预算（元）').fill('500')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByRole('alert')).toBeVisible()
  await expect(page.getByRole('heading', { name: '关键地点列表' })).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expect(page.locator('body')).toHaveScreenshot('mobile-print-risky-zero-place-fallback.png', { fullPage: true })
})
