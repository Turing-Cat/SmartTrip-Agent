import { expect, test } from '@playwright/test'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const guideUrl = pathToFileURL(resolve(process.cwd(), '../docs/agent-guide/index.html')).href

test('agent guide exposes the real workflow and interactive State contract', async ({ page }) => {
  await page.goto(guideUrl)

  await expect(page.getByRole('heading', { name: /它先规划，\s*再证明这份计划站得住。/ })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'LangGraph 怎样处理一次请求？' })).toBeVisible()
  const finalNode = page.getByRole('button', { name: /汇总结果/ })
  await finalNode.scrollIntoViewIfNeeded()
  await expect(finalNode).toBeVisible()

  const routeNode = page.getByRole('button', { name: /复核关键路线/ })
  await routeNode.scrollIntoViewIfNeeded()
  await routeNode.click()
  await expect(page.getByRole('heading', { name: '复核关键路线' })).toBeVisible()
  await expect(page.getByText('route_tool · check_plan · requirement · checks')).toBeVisible()
  await expect(page.getByRole('note')).toContainText('不是当前请求的实时运行轨迹')
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
})

test('mobile agent guide makes the horizontally scrollable graph explicit', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'mobile')
  await page.goto(guideUrl)

  await expect(page.getByText('横向滑动查看全部节点 →')).toBeVisible()
  await expect(page.getByRole('heading', { name: '为什么这样设计？' })).toBeVisible()
  await expect(page.getByRole('heading', { name: '当前设计还缺什么？' })).toBeVisible()
  await expect(page.locator('body')).toHaveJSProperty('scrollWidth', await page.evaluate(() => window.innerWidth))
})
