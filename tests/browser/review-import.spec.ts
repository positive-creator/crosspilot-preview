import { test, expect } from '@playwright/test'

test('paste, preview, confirm and analyze comments without triggering collection', async ({
  page,
}, info) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  // Entire API contract is synthetic; no live data or model calls.
  const errors: string[] = []
  const writes: string[] = []
  let submitted: any
  let authorization = ''
  const id = '00000000-0000-4000-8000-000000000007'
  page.on('pageerror', (error) => errors.push(error.message))
  page.on('request', (request) => {
    if (request.method() === 'POST') writes.push(new URL(request.url()).pathname)
  })
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: {
        status: 'ok',
        provider_configured: false,
        model_configured: true,
        collection_authorized: false,
        model_authorized: true,
        live_access_required: true,
        max_reviews: 2,
      },
    }),
  )
  await page.route('**/api/analysis/import', (route) => {
    submitted = route.request().postDataJSON()
    authorization = route.request().headers().authorization || ''
    return route.fulfill({ status: 202, json: { id, status: 'queued', stage: '合成导入任务排队' } })
  })
  await page.route(`**/api/analysis/${id}`, (route) =>
    route.fulfill({
      json: {
        id,
        status: 'complete',
        stage: '分析完成',
        request: submitted,
        result: {
          product: {
            asin: 'B07PVFB73Y',
            marketplace: 'US',
            title: submitted.product_title,
            description: null,
            bullet_points: [],
            price: null,
            currency: null,
            url: 'https://www.amazon.com/dp/B07PVFB73Y',
            retrieved_at: '2026-12-01T00:00:00Z',
          },
          collection: {
            returned: 2,
            usable: 2,
            duplicates: 0,
            missing_fields: {},
            warnings: ['合成契约测试'],
          },
          source: 'Amazon 登录浏览器评论导入（合成测试）',
          retrieved_at: '2026-12-01T00:00:00Z',
          applicability: '合成测试，非市场研究',
          collection_ids: ['synthetic-import'],
          costs: { actual_usd: 0, billing_verified: false, note: '合成测试无外部调用' },
          results: submitted.hypotheses.map((h: any) => ({
            hypothesis_id: h.id,
            status: 'INSUFFICIENT',
            counts: { SUPPORT: 0, OPPOSE: 0, NEUTRAL: 2, IRRELEVANT: 0 },
            evidence: submitted.reviews.map((r: any) => ({
              review: {
                ...r,
                evidence_id: r.review_id,
                marketplace: 'US',
                source: 'amazon_browser_import',
                original_date: null,
                language: null,
                verified_purchase: null,
                helpful_votes: null,
                retrieved_at: '2026-12-01T00:00:00Z',
                record_locator: 'synthetic-import:' + r.review_id,
                missing_fields: [],
              },
              judgment: {
                evidence_id: r.review_id,
                stance: 'NEUTRAL',
                reason: '合成测试判断',
                quote: r.text,
                translation_zh: '合成测试译文',
              },
            })),
            ai_summary: '合成导入分析完成，仅用于回归测试。',
            gaps: ['合成样本不代表市场'],
            questions: ['问题1', '问题2', '问题3'],
            copy_a: '合成文案A',
            copy_b: '合成文案B',
            actions: ['核对原文'],
            inference_label: '合成测试',
          })),
        },
      },
    }),
  )
  await page.goto('/workspace')
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  await page.getByRole('button', { name: '添加卖点假设' }).click()
  await page.getByLabel('卖点 4 内容').fill('SYNTHETIC 轻便更重要')
  for (let n = 1; n <= 3; n++) await page.getByLabel(`卖点 ${n} 内容`).fill(`SYNTHETIC claim ${n}`)
  await page.getByLabel('目标市场 *', { exact: true }).fill('SYNTHETIC target')
  await page.getByLabel('ASIN 或商品链接 *', { exact: true }).fill('B07PVFB73Y')
  await page.getByRole('button', { name: '进入评论编辑区', exact: true }).click()
  await expect(page.getByRole('button', { name: '搜索商品（最多 2 条）' })).toHaveCount(0)
  const analyze = page.getByRole('button', { name: '分析已导入评论', exact: true })
  await expect(analyze).toBeDisabled()
  await page.getByLabel('商品名称', { exact: false }).fill('SYNTHETIC 自定义收纳袋')
  await page
    .getByLabel('评论 1 原文', { exact: false })
    .fill('SYNTHETIC: Lightweight bags work well.')
  await page
    .getByLabel('评论 1 来源链接', { exact: false })
    .fill('https://www.amazon.com/portal/customer-reviews/srp/-/RTESTONE123/ref=tracking?ie=UTF8')
  await page.getByRole('button', { name: '添加一条评论', exact: false }).click()
  await page.getByLabel('评论 2 原文', { exact: false }).fill('SYNTHETIC: I prefer a smaller bag.')
  await page
    .getByLabel('评论 2 来源链接', { exact: false })
    .fill('https://www.amazon.de/gp/customer-reviews/RTESTTWO123')
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('所选站点')
  expect(writes).toEqual([])
  await page
    .getByLabel('评论 2 来源链接', { exact: false })
    .fill('https://www.amazon.com/gp/customer-reviews/RTESTTWO123')
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await expect(
    page.getByRole('region', { name: '评论导入预览' }).or(page.locator('.import-preview')),
  ).toContainText('SYNTHETIC: Lightweight')
  const confirm = page.getByRole('button', { name: '确认导入 2 条评论', exact: true })
  await expect(confirm).toBeDisabled()
  await page.getByRole('checkbox', { name: /这些评论来自所选商品/ }).check()
  await confirm.click()
  await expect(analyze).toBeEnabled()
  expect(writes).toEqual([])
  // Editing invalidates approval; the old preview must never be submitted.
  await page.getByRole('button', { name: '返回编辑评论', exact: true }).click()
  await page.getByLabel('评论 1 原文', { exact: false }).fill('SYNTHETIC: Edited original text.')
  await expect(analyze).toBeDisabled()
  await expect(page.locator('.import-preview')).toHaveCount(0)
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await page.getByRole('checkbox', { name: /这些评论来自所选商品/ }).check()
  await page.getByRole('button', { name: '确认导入 2 条评论', exact: true }).click()
  await page.screenshot({
    path: `test-results/${info.project.name}-review-import-preview.png`,
    fullPage: true,
  })
  await analyze.click()
  await expect(page.getByText('Amazon 消费者评论 · 登录浏览器导入').first()).toBeVisible()
  expect(writes).toEqual(['/api/analysis/import'])
  expect(authorization).toBe('')
  expect(submitted.reviews[0].text).toBe('SYNTHETIC: Edited original text.')
  expect(submitted.reviews[0].source_url).toBe(
    'https://www.amazon.com/gp/customer-reviews/RTESTONE123',
  )
  expect(submitted.hypotheses[3].text).toBe('SYNTHETIC 轻便更重要')
  expect(submitted.max_reviews).toBe(2)
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain('SYNTHETIC-ACCESS')
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  )
  expect(errors).toEqual([])
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  await page.getByLabel('ASIN 或商品链接', { exact: false }).fill('B000000000')
  await page.getByRole('button', { name: '进入评论编辑区', exact: true }).click()
  await expect(analyze).toBeDisabled()
  await page.unroute(`**/api/analysis/${id}`)
  await page.route(`**/api/analysis/${id}`, (route) =>
    route.fulfill({
      status: 503,
      json: { error: { code: 'SYNTHETIC_QUERY_FAILURE', message: '合成任务查询失败' } },
    }),
  )
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await page.getByRole('checkbox', { name: /这些评论来自所选商品/ }).check()
  await page.getByRole('button', { name: '确认导入 2 条评论', exact: true }).click()
  await analyze.click()
  await expect(page.getByRole('alert')).toContainText('合成任务查询失败')
  await expect(page.locator('#review-import-editor .task-id')).toContainText(id)
  await expect(page.locator('#review-import-editor .task-id')).toContainText('重新提交前请先核对')
  expect(writes).toEqual(['/api/analysis/import', '/api/analysis/import'])
  await expect(analyze).toBeDisabled()
  await page.screenshot({
    path: `test-results/${info.project.name}-review-import-error.png`,
    fullPage: true,
  })
})
