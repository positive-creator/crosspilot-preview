import { test, expect } from '@playwright/test'
import { taskFixture } from '../fixtures/analysis-task'

test.beforeEach(async ({ page }) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  await page.route('**/api/health', (r) =>
    r.fulfill({
      json: {
        status: 'ok',
        provider_configured: true,
        collection_authorized: true,
        model_configured: true,
        model_authorized: true,
        max_reviews: 2,
      },
    }),
  )
})

test('default evidence flow finds a product and collects before analysis without pasted reviews', async ({
  page,
}) => {
  const id = '00000000-0000-4000-8000-000000000088'
  const writes: string[] = []
  let submitted: any
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(new URL(r.url()).pathname)
  })
  await page.route('**/api/amazon/search', (r) =>
    r.fulfill({
      json: {
        products: [
          {
            asin: 'B07PVFB73Y',
            title: 'SYNTHETIC travel bag',
            url: 'https://www.amazon.com/dp/B07PVFB73Y',
          },
        ],
        estimated_record_credits: 1,
      },
    }),
  )
  await page.route('**/api/analysis', (r) => {
    submitted = r.request().postDataJSON()
    return r.fulfill({ status: 202, json: { id, status: 'queued', stage: 'SYNTHETIC collecting' } })
  })
  await page.route('**/api/analysis/' + id, (r) =>
    r.fulfill({
      json: taskFixture(id, {
        ...submitted,
        reviews: [{ review_id: 'RSYNTHETIC123', text: 'SYNTHETIC collected original' }],
      }),
    }),
  )
  await page.goto('/workspace?new=1')
  await page.getByRole('button', { name: '已有想法，直接验证' }).click()
  await page.getByLabel('观点概括', { exact: true }).fill('SYNTHETIC concise viewpoint')
  await page.getByLabel('你想验证什么？').fill('SYNTHETIC question')
  await page.getByRole('button', { name: '确认问题，找证据' }).click()
  await expect(page.getByRole('button', { name: '自动获取 Amazon 评论', exact: true })).toHaveClass(
    /active/,
  )
  await expect(page.getByLabel('评论 1 原文 *', { exact: true })).toHaveCount(0)
  await page.getByLabel('找一款对照商品').fill('travel bag')
  await page.getByRole('button', { name: '搜索 Amazon', exact: true }).click()
  await page.getByRole('button', { name: /SYNTHETIC travel bag/ }).click()
  await page.getByRole('button', { name: '自动获取并分析', exact: true }).click()
  await expect(page.locator('.finding-summary')).toContainText('SYNTHETIC result')
  expect(submitted.asin_or_url).toBe('B07PVFB73Y')
  expect(submitted.hypotheses[0].viewpoint_summary).toBe('SYNTHETIC concise viewpoint')
  expect(submitted.reviews).toBeUndefined()
  expect(writes).toEqual(['/api/amazon/search', '/api/analysis'])
})

test('blocked automatic collection keeps product and question for optional recovery', async ({
  page,
}) => {
  const id = '00000000-0000-4000-8000-000000000089'
  let submitted: any
  await page.route('**/api/analysis', (r) => {
    submitted = r.request().postDataJSON()
    return r.fulfill({ status: 202, json: { id, status: 'queued', stage: 'SYNTHETIC' } })
  })
  await page.route('**/api/analysis/' + id, (r) => {
    const task = taskFixture(id, { ...submitted, reviews: [] }) as any
    task.result.collection.review_access = 'login_required'
    task.result.results.forEach((result: any) => {
      result.analysis_kind = 'system'
      result.ai_summary = 'SYNTHETIC no accessible reviews'
    })
    return r.fulfill({ json: task })
  })
  await page.goto('/workspace?new=1')
  await page.getByRole('button', { name: '已有想法，直接验证' }).click()
  await page.getByLabel('你想验证什么？').fill('SYNTHETIC question preserved')
  await page.getByRole('button', { name: '确认问题，找证据' }).click()
  await page.getByLabel('商品链接或 ASIN *', { exact: true }).fill('B07PVFB73Y')
  await page.getByRole('button', { name: '自动获取并分析', exact: true }).click()
  await expect(page.locator('.finding-summary')).toBeVisible()
  await page.getByRole('button', { name: '保留商品，补充评论' }).click()
  await expect(page.getByLabel('商品链接或 ASIN *', { exact: true })).toHaveValue('B07PVFB73Y')
  await expect(page.locator('.flow-current-question')).toContainText('SYNTHETIC question preserved')
  await expect(page.getByLabel('评论 1 原文 *', { exact: true })).toBeVisible()
})
