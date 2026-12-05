import { test, expect } from '@playwright/test'
const source = {
  title: '合成测试：收纳包怎么选',
  excerpt: '合成测试摘录：隔层多是否就更好用？',
  source_url: 'https://www.zhihu.com/question/123/answer/456?utm_source=api',
  origin: 'snapshot',
  author: null,
}
test.beforeEach(async ({ page }) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: {
        status: 'ok',
        max_reviews: 2,
        live_access_required: true,
        model_configured: true,
        model_authorized: true,
      },
    }),
  )
  await page.route('**/api/zhihu/status', (route) =>
    route.fulfill({ json: { configured: false, enabled: false, daily_limit: 3 } }),
  )
  await page.route('**/api/zhihu/search**', (route) =>
    route.fulfill({
      json: {
        query: '旅行收纳包',
        mode: 'snapshot',
        items: [source],
        cached: true,
        notice: '合成测试历史摘录，非实时检索。',
      },
    }),
  )
})
test('enabled integration defaults to real search and only calls it on explicit submit', async ({
  page,
}, info) => {
  let writes = 0,
    snapshots = 0
  await page.route('**/api/zhihu/status', (route) =>
    route.fulfill({ json: { configured: true, enabled: true, daily_limit: 3 } }),
  )
  await page.route('**/api/zhihu/search**', (route) => {
    if (route.request().method() === 'GET') {
      snapshots++
      return route.fulfill({ json: { items: [source], mode: 'snapshot', notice: '历史资料' } })
    }
    writes++
    expect(route.request().headers().authorization).toBeUndefined()
    return route.fulfill({
      json: {
        items: [{ ...source, origin: 'live', author: '合成测试作者' }],
        mode: 'live',
        cached: false,
        notice: '合成实时检索摘要',
      },
    })
  })
  await page.goto('/zhihu')
  await expect(page.getByRole('button', { name: '知乎实时检索', exact: true })).toHaveClass(
    /active/,
  )
  await expect(page.getByText(/知乎实时检索已接入/)).toBeVisible()
  await expect(page.getByText(/没有可用摘录/)).toHaveCount(0)
  expect(writes).toBe(0)
  expect(snapshots).toBe(0)
  await page.screenshot({
    path: `backend/data/zhihu-ui/${info.project.name}-live-ready.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: '检索知乎', exact: true }).click()
  await expect(page.getByText('合成测试作者', { exact: true })).toBeVisible()
  await expect(page.getByText('知乎 API 摘要', { exact: true })).toBeVisible()
  expect(writes).toBe(1)
  expect(snapshots).toBe(0)
  await page.screenshot({
    path: `backend/data/zhihu-ui/${info.project.name}-live-result.png`,
    fullPage: true,
  })
})
test('source selection enters real import without running analysis; compact entry is honest', async ({
  page,
}, info) => {
  const writes: string[] = [],
    errors: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  page.on('pageerror', (e) => errors.push(e.message))
  await page.goto('/zhihu')
  await expect(page.getByRole('heading', { name: /这个知乎观点/ })).toBeVisible()
  await expect(page.getByText(source.excerpt)).toBeVisible()
  await page.screenshot({
    path: `test-results/${info.project.name}-zhihu-source.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: '知乎实时检索', exact: true }).click()
  await expect(page.getByRole('button', { name: '检索知乎', exact: true })).toBeDisabled()
  await expect(page.getByText(source.excerpt)).toHaveCount(0)
  await page.getByRole('button', { name: '历史摘录', exact: true }).click()
  await page.getByRole('button', { name: '查找摘录', exact: true }).click()
  await page.getByRole('button', { name: '验证这个观点', exact: true }).click()
  await expect(page.getByLabel('你想验证的卖点假设')).toBeFocused()
  await page.screenshot({
    path: `test-results/${info.project.name}-zhihu-selection.png`,
    fullPage: true,
  })
  await page.getByLabel('你想验证的卖点假设').fill('隔层越多越好用')
  await page.getByRole('button', { name: '带入完整工作台' }).click()
  await expect(page).toHaveURL(/workspace\?from=zhihu/)
  await expect(page.getByRole('heading', { name: '这次验证从一个知乎观点开始' })).toBeVisible()
  await expect(page.locator('.zhihu-context blockquote')).toHaveText(source.excerpt)
  await expect(page.getByRole('button', { name: '演示模式', exact: true })).toHaveCount(0)
  await expect(page.getByRole('textbox', { name: '卖点 1 内容', exact: true })).toHaveValue(
    '隔层越多越好用',
  )
  expect(writes).toEqual([])
  await page.screenshot({
    path: `test-results/${info.project.name}-zhihu-workspace.png`,
    fullPage: true,
  })
  await page.goto('/embed')
  await expect(page.locator('.app-header')).toHaveCount(0)
  await expect(page.getByText('可嵌入原型 · 尚未接入知乎官方板块')).toBeVisible()
  await expect(page.getByRole('link', { name: '开始验证观点' })).toHaveAttribute('target', '_blank')
  await page.screenshot({
    path: `test-results/${info.project.name}-zhihu-embed.png`,
    fullPage: true,
  })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  expect(errors).toEqual([])
})
test('manual sources validate links and never fetch an arbitrary URL', async ({ page }) => {
  await page.goto('/zhihu')
  await expect(page.getByText(source.excerpt)).toBeVisible()
  await page.getByText('我已经有知乎链接，手动添加来源').click()
  await page.getByLabel('原文标题', { exact: true }).fill('合成手动来源')
  await page.getByLabel('知乎内容链接', { exact: true }).fill('https://evil.example/question/123')
  await page.getByLabel('原文摘录', { exact: true }).fill('合成手动摘录')
  await page.getByRole('button', { name: '选择这条手动来源' }).click()
  await expect(page.getByRole('alert')).toContainText('知乎问题、回答、文章或想法链接')
  await page
    .getByLabel('知乎内容链接', { exact: true })
    .fill('https://www.zhihu.com/question/123?token=DROP')
  await page.getByRole('button', { name: '选择这条手动来源' }).click()
  await expect(page.locator('.zhihu-selection')).toContainText('手动摘录')
})
test('saved analysis restores its source and discussion draft without new writes', async ({
  page,
  context,
}, info) => {
  const id = '00000000-0000-4000-8000-000000000009'
  const hypotheses = [
    { id: 'capacity', text: '容量越大越好' },
    { id: 'pockets', text: '隔层越多越好' },
    { id: 'price', text: '价格越低越好' },
  ]
  const writes: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.route(`**/api/analysis/${id}`, (route) =>
    route.fulfill({
      json: {
        id,
        created_at: '2026-12-02T00:00:00Z',
        status: 'complete',
        stage: '完成',
        request: {
          asin_or_url: 'B07PVFB73Y',
          marketplace: 'US',
          target_market: '合成测试',
          max_reviews: 2,
          hypotheses,
          zhihu_context: source,
        },
        result: {
          product: { asin: 'B07PVFB73Y', marketplace: 'US', title: '合成商品', description: null },
          collection: {
            returned: 0,
            usable: 0,
            duplicates: 0,
            empty: 0,
            invalid: 0,
            mismatched_asin: 0,
            missing_fields: {},
          },
          source: '合成浏览器测试',
          applicability: '合成测试',
          results: hypotheses.map((h) => ({
            hypothesis_id: h.id,
            status: 'INSUFFICIENT',
            counts: { SUPPORT: 0, OPPOSE: 0, NEUTRAL: 0, IRRELEVANT: 0 },
            evidence: [],
            ai_summary: '合成测试证据不足',
            gaps: ['合成缺口'],
            questions: ['如何取舍？'],
            copy_a: 'A',
            copy_b: 'B',
            actions: ['核对来源'],
            inference_label: '合成测试',
          })),
        },
      },
    }),
  )
  await page.goto(`/workspace?task=${id}`)
  await expect(page.getByRole('heading', { name: '带回知乎继续讨论' })).toBeVisible()
  await page.getByRole('button', { name: '复制讨论草稿', exact: true }).click()
  const draft = await page.evaluate(() => navigator.clipboard.readText())
  expect(draft).toContain('知乎观点未计入消费者支持率')
  expect(draft).toContain(source.source_url)
  await page.screenshot({
    path: `test-results/${info.project.name}-zhihu-draft.png`,
    fullPage: true,
  })
  await page.goto('/projects')
  await page.getByRole('link', { name: '查看项目' }).first().click()
  await expect(page.locator('.zhihu-context blockquote')).toHaveText(source.excerpt)
  expect(writes).toEqual([])
})
