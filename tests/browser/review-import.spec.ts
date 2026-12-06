import { test, expect } from '@playwright/test'
import { taskFixture } from '../fixtures/analysis-task'
test('one-question review analysis requires fresh approval, preserves task after failure and never collects', async ({
  page,
}) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  const id = '00000000-0000-4000-8000-000000000007'
  let submitted: any
  const writes: string[] = []
  let fail = false
  await page.route('**/api/analysis/import', (r) => {
    submitted = r.request().postDataJSON()
    return r.fulfill({ status: 202, json: { id, status: 'queued', stage: 'SYNTHETIC queued' } })
  })
  await page.route('**/api/analysis/' + id, (r) =>
    fail
      ? r.fulfill({
          status: 503,
          json: { error: { code: 'SYNTHETIC', message: 'SYNTHETIC task read failed' } },
        })
      : r.fulfill({ json: taskFixture(id, submitted) }),
  )
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(new URL(r.url()).pathname)
  })
  await page.goto('/workspace')
  await page.getByRole('button', { name: '已有想法，直接验证' }).click()
  await page.getByLabel('你想验证什么？').fill('SYNTHETIC single question')
  await page.getByRole('button', { name: '确认问题，找证据' }).click()
  await page.getByRole('button', { name: '补充已有评论', exact: true }).click()
  await page.getByLabel('商品链接或 ASIN *', { exact: true }).fill('B07PVFB73Y')
  await page.getByLabel('商品名称 *', { exact: true }).fill('SYNTHETIC product')
  await page.getByLabel('评论 1 原文 *', { exact: true }).fill('SYNTHETIC exact original')
  await page
    .getByLabel('评论 1 来源链接 *', { exact: true })
    .fill('https://www.amazon.com/gp/customer-reviews/RTESTONE123')
  const analyze = page.getByRole('button', { name: '开始 AI 对照' })
  await expect(analyze).toBeDisabled()
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await expect(page.getByRole('button', { name: '确认导入 1 条评论' })).toBeDisabled()
  await page.getByRole('checkbox', { name: /这些评论来自所选商品/ }).check()
  await page.getByRole('button', { name: '确认导入 1 条评论' }).click()
  await expect(analyze).toBeEnabled()
  expect(writes).toEqual([])
  await analyze.click()
  await expect(page.locator('.finding-summary')).toContainText('SYNTHETIC result')
  expect(submitted.hypotheses).toHaveLength(1)
  expect(submitted.reviews[0].text).toBe('SYNTHETIC exact original')
  expect(writes).toEqual(['/api/analysis/import'])
  await page.getByRole('button', { name: '补充评论', exact: true }).click()
  await expect(analyze).toBeDisabled()
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await page.getByRole('checkbox', { name: /这些评论来自所选商品/ }).check()
  await page.getByRole('button', { name: '确认导入 1 条评论' }).click()
  fail = true
  await analyze.click()
  await expect(page.getByRole('alert')).toContainText('SYNTHETIC task read failed')
  await expect(analyze).toBeDisabled()
  expect(writes).toEqual(['/api/analysis/import', '/api/analysis/import'])
})
