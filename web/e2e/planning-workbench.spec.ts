import { expect, test } from '@playwright/test'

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
