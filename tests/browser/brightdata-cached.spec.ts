import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'

test('real Bright Data cached search to evidence and history without additional collection', async ({
  page,
  request,
}, info) => {
  test.skip(
    process.env.BRIGHTDATA_CACHED_ACCEPTANCE !== 'true',
    'Requires a completed small real collection and a zero-budget backend.',
  )
  await page.request.post('/api/session/login', {
    data: { username: 'owner', password: process.env.E2E_OWNER_PASSWORD || 'LOCAL-UI-CHECK' },
  })
  const report = JSON.parse(readFileSync('backend/data/brightdata-smoke.json', 'utf8'))
  expect(['complete', 'partial']).toContain(report.status)
  const before = await (await request.get('/api/amazon/budget')).json()
  expect(before.monthly_limit).toBe(0) // Any uncached collection MUST be rejected.
  const cached = await (await request.get(`/api/amazon/products/${report.asin}/reviews`)).json()
  const firstText = cached.reviews[0]?.text
  await page.goto('/workspace?mode=demo')
  await expect(page.getByRole('button', { name: '开始模拟分析', exact: true })).toBeEnabled()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  if (await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).isVisible()) {
    await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).check()
    await page.getByLabel('ASIN 或商品链接 *', { exact: true }).fill('B07PVFB73Y')
  }
  await expect(page.getByText('数据源：已配置')).toBeVisible()
  await page.getByLabel('按关键词找商品').fill('packing cubes')
  await page.getByRole('button', { name: '搜索商品（最多 2 条）', exact: true }).click()
  await page.getByRole('button', { name: new RegExp('选择 ' + report.asin) }).click()
  await expect(page.getByLabel('ASIN 或商品链接 *')).toHaveValue(report.asin)
  await page.getByRole('button', { name: '开始真实分析', exact: true }).click()
  await expect(page.getByText('分析完成 · 本地保存', { exact: true })).toBeAttached()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '评论与证据' }).click()
  await expect(page.locator('.evidence-card')).toHaveCount(cached.reviews.length)
  if (firstText)
    await expect(page.locator('.evidence-card .translation').first()).toHaveText(firstText)
  else await expect(page.getByText(/评论采集受限：Amazon 要求登录/).first()).toBeVisible()
  if (firstText) {
    await expect(page.locator('.evidence-card .mock-label').first()).toHaveText('真实来源记录')
    await expect(page.locator('.evidence-card .judgment').first()).toHaveText('未判断')
  }
  await expect(
    page.locator('.evidence-card .evidence-reason strong').filter({ hasText: 'AI 立场判断理由' }),
  ).toHaveCount(0)
  await page.screenshot({
    path: `docs/screenshots/${info.project.name}-brightdata-real.png`,
    fullPage: true,
  })
  await page.goto('/projects')
  await expect(page.getByRole('link', { name: '查看项目' })).toHaveCount(1)
  await page.reload()
  await page.getByRole('link', { name: '查看项目' }).click()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '评论与证据' }).click()
  if (firstText)
    await expect(page.locator('.evidence-card .translation').first()).toHaveText(firstText)
  else await expect(page.getByText(/评论采集受限：Amazon 要求登录/).first()).toBeVisible()
  const after = await (await request.get('/api/amazon/budget')).json()
  expect(after.reserved_or_delivered_credits).toBe(before.reserved_or_delivered_credits)
})
