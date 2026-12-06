import { test, expect } from '@playwright/test'
import { taskFixture } from '../fixtures/analysis-task'

const ready = {
  asin: 'B07PVFB73Y',
  marketplace: 'US',
  title: 'SYNTHETIC ready travel bag',
  url: 'https://www.amazon.com/dp/B07PVFB73Y',
  review_count: 2,
  retrieved_at: '2026-12-04T08:00:00Z',
  source: '登录浏览器导入',
}
test.beforeEach(async ({ page }) => {
  await page.route('**/api/amazon/ready-products', (r) =>
    r.fulfill({ json: { products: [ready] } }),
  )
  await page.route('**/api/health', (r) =>
    r.fulfill({
      json: {
        status: 'ok',
        provider_configured: false,
        collection_authorized: false,
        model_configured: true,
        model_authorized: true,
        max_reviews: 2,
        preview_task_id: '00000000-0000-4000-8000-000000000090',
      },
    }),
  )
})

test('judge signs in with one click and runs new AI from saved real-source records without form filling', async ({
  page,
}) => {
  const id = '00000000-0000-4000-8000-000000000091'
  const writes: string[] = []
  let submitted: any
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(new URL(r.url()).pathname)
  })
  await page.route('**/api/analysis', (r) => {
    submitted = r.request().postDataJSON()
    return r.fulfill({
      status: 202,
      json: { id, status: 'queued', stage: 'SYNTHETIC cached review analysis' },
    })
  })
  await page.route('**/api/analysis/' + id, (r) => {
    const t = taskFixture(id, {
      ...submitted,
      reviews: [
        {
          review_id: 'RSYNTHETIC123',
          text: 'SYNTHETIC original cached text',
          source: 'amazon_browser_import',
          retrieved_at: ready.retrieved_at,
        },
      ],
    }) as any
    t.result.collection.review_access = 'cached'
    t.result.applicability = 'SYNTHETIC 使用已存真实评论，并非本次抓取。'
    return r.fulfill({ json: t })
  })
  await page.goto('/workspace?judge=1')
  await expect(page).toHaveURL(/\/login/)
  await page.getByRole('button', { name: '评委一键体验' }).click()
  await expect(page.getByLabel('你想验证什么？')).toHaveValue(/容量更大/)
  await expect(page).toHaveURL(/judge=1/)
  await page.reload()
  await expect(page.getByLabel('你想验证什么？')).toHaveValue(/容量更大/)
  await page.getByRole('button', { name: '确认问题，找证据' }).click()
  await expect(page.getByLabel('商品链接或 ASIN *', { exact: true })).toHaveCount(0)
  await expect(page.locator('.ready-product-list')).toContainText('2026-12-04')
  await page.getByRole('button', { name: '用真实评论开始 AI 验证' }).click()
  await expect(page.locator('.finding-summary')).toContainText('SYNTHETIC result')
  await expect(page.locator('.scope-line')).toContainText('并非本次抓取')
  expect(writes).toEqual(['/api/session/login', '/api/analysis'])
  expect(submitted.reviews).toBeUndefined()
  expect(submitted.asin_or_url).toBe(ready.asin)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})

test('already signed-in judge follows the protected destination instead of the overview', async ({
  page,
}) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  await page.goto('/login?next=' + encodeURIComponent('/workspace?judge=1'))
  await expect(page.getByRole('heading', { name: '评委快速验证' })).toBeVisible()
})
