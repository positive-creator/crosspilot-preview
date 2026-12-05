import { test, expect } from '@playwright/test'
const asin = 'B07PVFB73Y'
test.beforeEach(async ({ page }) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
})
test('login-blocked task continues through local saved-page review import', async ({
  page,
}, info) => {
  let access: 'login_required' | 'empty' = 'login_required'
  const writes: string[] = [],
    errors: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  page.on('pageerror', (e) => errors.push(e.message))
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: { status: 'ok', model_configured: true, model_authorized: true, max_reviews: 2 },
    }),
  )
  await page.route('**/api/analysis/00000000-0000-4000-8000-000000000010', (route) =>
    route.fulfill({
      json: {
        id: '00000000-0000-4000-8000-000000000010',
        status: 'complete',
        stage: '等待导入真实评论',
        created_at: '2026-12-02T00:00:00Z',
        request: {
          asin_or_url: asin,
          marketplace: 'US',
          max_reviews: 2,
          target_market: '合成测试',
          hypotheses: ['容量', '隔层', '价格'].map((text, i) => ({ id: 'h' + i, text })),
        },
        result: {
          product: { asin, marketplace: 'US', title: '合成测试商品', description: '合成说明' },
          source: 'Bright Data',
          collection: {
            usable: 0,
            returned: 1,
            invalid: 1,
            duplicates: 0,
            missing_fields: {},
            review_access: access,
          },
          results: ['h0', 'h1', 'h2'].map((h) => ({
            hypothesis_id: h,
            status: 'INSUFFICIENT',
            analysis_kind: 'system',
            counts: {},
            evidence: [],
            ai_summary: '评论要求登录，未运行 AI',
            gaps: ['缺少评论'],
            questions: [],
            copy_a: '',
            copy_b: '',
            actions: [],
            inference_label: '系统检查',
          })),
        },
      },
    }),
  )
  await page.goto('/workspace?task=00000000-0000-4000-8000-000000000010')
  await expect(
    page.getByRole('heading', { name: '商品资料已保留，补上评论就能继续' }),
  ).toBeVisible()
  await expect(page.getByRole('link', { name: '打开原评论页' })).toHaveAttribute(
    'href',
    `https://www.amazon.com/product-reviews/${asin}`,
  )
  await page.screenshot({
    path: `backend/data/recovery-ui/${info.project.name}-recovery.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: '保留商品，改用浏览器评论' }).click()
  await expect(page.getByLabel('商品名称 *', { exact: true })).toHaveValue('合成测试商品')
  await page.getByText('从已登录浏览器保存的页面读取评论', { exact: true }).click()
  const html = `<html><head><link rel="canonical" href="https://www.amazon.com/product-reviews/${asin}"></head><body><a data-hook="product-link" href="/dp/${asin}">合成商品</a><script>window.SHOULD_NOT_EXECUTE=true</script>${[1, 2, 3].map((i) => `<div data-hook="review" id="RTEST00${i}"><span data-hook="review-body">SYNTHETIC ORIGINAL ${i}${i === 1 ? '<br>SECOND LINE' : ''}</span></div>`).join('')}</body></html>`
  await page
    .getByLabel('选择已保存的 Amazon 评论页面')
    .setInputFiles({ name: 'reviews.html', mimeType: 'text/html', buffer: Buffer.from(html) })
  await expect(page.getByLabel('评论 1 原文 *', { exact: true })).toHaveValue(
    'SYNTHETIC ORIGINAL 1\nSECOND LINE',
  )
  await expect(page.getByLabel('评论 2 来源链接 *', { exact: true })).toHaveValue(
    'https://www.amazon.com/gp/customer-reviews/RTEST002',
  )
  await expect(page.getByText(/页面发现 3 条可读评论/)).toBeVisible()
  expect(await page.evaluate(() => (window as any).SHOULD_NOT_EXECUTE)).toBeUndefined()
  await page.screenshot({
    path: `backend/data/recovery-ui/${info.project.name}-import.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await expect(page.getByRole('heading', { name: '核对即将导入的内容' })).toBeVisible()
  expect(writes).toEqual([])
  expect(errors).toEqual([])
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  access = 'empty'
  await page.reload()
  await expect(page.locator('.review-recovery')).toContainText('本次未取得可用评论。')
  await expect(page.locator('.review-recovery')).not.toContainText('要求登录')
  await expect(page.locator('.review-recovery')).not.toContainText('阻止了')
  await page.screenshot({
    path: `backend/data/recovery-ui/${info.project.name}-empty.png`,
    fullPage: true,
  })
})

test('local parser rejects saved login page and wrong ASIN without uploading HTML', async ({
  page,
}) => {
  await page.route('**/api/health', (route) =>
    route.fulfill({ json: { status: 'ok', max_reviews: 2 } }),
  )
  await page.goto('/workspace')
  if (await page.getByRole('tab', { name: '产品与假设' }).isVisible())
    await page.getByRole('tab', { name: '产品与假设' }).click()
  await page.getByLabel('ASIN 或商品链接 *', { exact: true }).fill('B07PVFB73Y')
  if (await page.getByRole('tab', { name: '评论与证据' }).isVisible())
    await page.getByRole('tab', { name: '评论与证据' }).click()
  await page.getByText('从已登录浏览器保存的页面读取评论', { exact: true }).click()
  const upload = page.getByLabel('选择已保存的 Amazon 评论页面')
  await upload.setInputFiles({
    name: 'login.html',
    mimeType: 'text/html',
    buffer: Buffer.from(`<input id="ASIN" value="${asin}"><h1>Sign in</h1>`),
  })
  await expect(page.getByRole('alert')).toContainText('没有可读取的评论')
  await upload.setInputFiles({
    name: 'other.html',
    mimeType: 'text/html',
    buffer: Buffer.from('<input id="ASIN" value="B08S35399Y">'),
  })
  await expect(page.getByRole('alert')).toContainText('无法确认页面属于所选 ASIN')
})
