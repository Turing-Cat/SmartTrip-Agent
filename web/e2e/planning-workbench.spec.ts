import { expect, test, type Page } from '@playwright/test'
import { localIsoDate } from '../src/calendar'

const today = localIsoDate()

async function expectStableScreenshot(page: Page, name: string) {
  await page.locator('input[name="start_date"]').evaluateAll((inputs) => {
    for (const input of inputs) (input as HTMLInputElement).value = '2026-07-15'
  })
  await page.locator('.plan-result time').evaluateAll((dates) => {
    for (const date of dates) date.textContent = '2026-07-15'
  })
  await expect(page.locator('body')).toHaveScreenshot(name, {
    fullPage: true,
    maxDiffPixelRatio: 0.015,
  })
}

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
    body.map_presentation.omitted_activity_names = placeCount === 0
      ? ['宽窄巷子', '成都大熊猫繁育研究基地']
      : ['成都大熊猫繁育研究基地']
    await route.fulfill({ response, json: body })
  })
}

async function useSpatialStressFixture(page: Page) {
  await page.route('**/api/plans', async (route) => {
    const response = await route.fetch()
    const body = await response.json()
    body.map_presentation.places = [
      { day_number: 1, order: 1, name: '成都大熊猫繁育研究基地月亮产房区域', location: '104.145,30.734', motif: 'nature' },
      { day_number: 1, order: 2, name: '金沙遗址博物馆', location: '104.013,30.681', motif: 'culture' },
      { day_number: 2, order: 3, name: '四川博物院', location: '104.034,30.660', motif: 'culture' },
      { day_number: 2, order: 4, name: '天府国际金融中心双塔城市观景区域', location: '104.064,30.657', motif: 'urban_landmark' },
      { day_number: 3, order: 5, name: '青城山', location: '103.570,30.905', motif: 'mountain' },
      { day_number: 3, order: 6, name: '都江堰水利工程景区', location: '103.619,31.002', motif: 'water' },
      { day_number: 4, order: 7, name: '人民公园', location: '104.055,30.657', motif: 'nature' },
      { day_number: 4, order: 8, name: '东郊记忆艺术区', location: '104.124,30.673', motif: 'generic' },
      { day_number: 4, order: 9, name: '远方地理参照点', location: '116.397,39.908', motif: 'urban_landmark' },
    ]
    body.map_presentation.omitted_activity_names = []
    body.plan.stay_segments[0].days[0].time_blocks[1].activity.name = '成都大熊猫繁育研究基地月亮产房区域'
    await route.fulfill({ response, json: body })
  })
}

test('desktop: a successful demo plan is readable and exportable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await expect(page.getByRole('heading', { name: '成都 4 日计划' })).toBeVisible()
  await expect(page.getByText('已完成核验')).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toBeVisible()
  await expect(page.getByLabel('地图图例')).toContainText('6 个已定位地点')
  await expect(page.locator('.spatial-diagram-frame')).toHaveCSS('border-radius', '12px')
  await expect(page.getByRole('button', { name: '导出 PDF' })).toBeVisible()
  await expect(page.getByRole('button', { name: '复制计划摘要' })).toBeVisible()
  await expect(page.getByRole('button', { name: '下载 Markdown' })).toBeVisible()
  await expectStableScreenshot(page, 'desktop-success.png')
})

test('desktop: PDF export has a dedicated visual itinerary layout', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()
  await expect(page.getByRole('heading', { name: '成都 4 日计划' })).toBeVisible()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('SMARTTRIP · 可视化行程册')).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toBeVisible()
  await expect(page.locator('.spatial-diagram-background')).toHaveCSS('fill', 'rgb(240, 240, 240)')
  await expect(page.getByRole('button', { name: '导出 PDF' })).toBeHidden()
  await expect(page.locator('.day-card').first()).not.toHaveCSS('box-shadow', 'none')
  await expect(page.locator('.plan-heading')).not.toHaveCSS('background-image', /linear-gradient/)
  await expectStableScreenshot(page, 'desktop-print-itinerary.png')
})

test('mobile: a risky candidate is unmistakable and remains usable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  const budget = page.getByLabel('总预算（元）')
  await budget.fill('500')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await expect(page.getByRole('alert')).toContainText('风险候选计划')
  await expect(page.getByText('调整建议')).toBeVisible()
  await expect(page.getByRole('heading', { name: '成都 4 日风险候选计划' })).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'mobile-risky-candidate.png')
})

test('mobile: PDF export stays readable as a single-column itinerary', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()
  await expect(page.getByRole('heading', { name: '成都 4 日计划' })).toBeVisible()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('SMARTTRIP · 可视化行程册')).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'mobile-print-itinerary.png')
})

test('desktop print: one resolved place and an omitted-place note stay readable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await useSpatialFallback(page, 1)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await expect(page.getByLabel('地点坐标说明')).not.toHaveCSS('border-radius', /0px/)

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('文化地点')).toBeVisible()
  await expect(page.getByLabel('地点坐标说明')).toBeVisible()
  await expect(page.getByLabel('地点顺序连线')).toHaveCount(0)
  await expect(page.getByLabel('地点坐标说明')).not.toHaveCSS('border-radius', /0px/)
  await expectStableScreenshot(page, 'desktop-print-one-place-fallback.png')
})

test('desktop print: zero resolved places use the key-place list', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await useSpatialFallback(page, 0)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByLabel('地图图例')).toContainText('2 个待定位地点')
  await expect(page.getByLabel('地图图例')).not.toContainText('方位示意')
  await expect(page.getByRole('heading', { name: '关键地点列表' })).toBeVisible()
  await expect(page.getByRole('img', { name: '全程关键地点空间示意图' })).toHaveCount(0)
  await expectStableScreenshot(page, 'desktop-print-zero-place-fallback.png')
})

test('mobile print: one resolved place and an omitted-place note stay readable', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await useSpatialFallback(page, 1)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByText('文化地点')).toBeVisible()
  await expect(page.getByLabel('地点坐标说明')).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'mobile-print-one-place-fallback.png')
})

test('mobile print: risky zero-place fallback stays after the warning', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await useSpatialFallback(page, 0)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByLabel('总预算（元）').fill('500')
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByRole('alert')).toBeVisible()
  await expect(page.getByRole('heading', { name: '关键地点列表' })).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'mobile-print-risky-zero-place-fallback.png')
})

test('desktop: nine clustered and outlying places form a readable deterministic diagram', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await useSpatialStressFixture(page)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await expect(page.getByLabel('第 9 站：远方地理参照点')).toBeVisible()
  await expect(page.getByLabel('第 1 站：成都大熊猫繁育研究基地月亮产房区域')).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'desktop-spatial-stress.png')
})

test('mobile: nine clustered and outlying places do not overflow', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await useSpatialStressFixture(page)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await expect(page.getByLabel('第 9 站：远方地理参照点')).toBeVisible()
  await expect(page.getByLabel('第 1 站：成都大熊猫繁育研究基地月亮产房区域')).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'mobile-spatial-stress.png')
})

test('desktop print: nine clustered and outlying places stay legible in the booklet', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop')
  await useSpatialStressFixture(page)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByLabel('第 9 站：远方地理参照点')).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'desktop-print-spatial-stress.png')
})

test('mobile print: nine clustered and outlying places keep their numbered key', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await useSpatialStressFixture(page)
  await page.goto('/')
  await page.getByLabel('行程第 1 天').fill(today)
  await page.getByRole('button', { name: '生成并核验计划' }).click()

  await page.emulateMedia({ media: 'print' })

  await expect(page.getByLabel('第 9 站：远方地理参照点')).toBeVisible()
  await expect(page.locator('.spatial-mobile-key')).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
  await expectStableScreenshot(page, 'mobile-print-spatial-stress.png')
})
