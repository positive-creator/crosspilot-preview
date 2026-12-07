import { test, expect } from '@playwright/test'

test('full source, manual completion and structured summary survive the research handoff', async ({
  page,
}, info) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  const body = 'SYNTHETIC 完整论证与上下文。'.repeat(250) + '\nSYNTHETIC 最后一段适用限制'
  const source = {
    title: 'SYNTHETIC 完整来源',
    excerpt: body,
    source_url: 'https://www.zhihu.com/question/123/answer/456',
    origin: 'live',
    content_scope: 'api_summary',
  }
  await page.route('**/api/zhihu/status', (r) =>
    r.fulfill({ json: { configured: false, enabled: false, daily_limit: 3 } }),
  )
  await page.route('**/api/zhihu/search**', (r) =>
    r.fulfill({ json: { items: [source], mode: 'snapshot', notice: 'SYNTHETIC' } }),
  )
  let submitted: any
  let outlineCalls = 0
  await page.route('**/api/zhihu/outline', (r) => {
    outlineCalls++
    submitted = r.request().postDataJSON()
    return r.fulfill({
      json: {
        cached: false,
        items: submitted.sources.map((s: any) => ({
          key: s.key,
          summary: 'SYNTHETIC 完整概括：' + '便携与容量的取舍应当结合完整论证。'.repeat(24),
          points: ['SYNTHETIC 第一项完整依据', 'SYNTHETIC 第二项完整依据'],
          conditions: 'SYNTHETIC 短途与轻装场景',
          caveats: 'SYNTHETIC 不能代表全部使用者',
          question: 'SYNTHETIC 哪种容量更适合短途？',
          search_keyword: 'travel bags',
        })),
      },
    })
  })
  await page.goto('/workspace?new=1')
  await page.getByLabel('商品或讨论关键词').fill('SYNTHETIC')
  await page.getByRole('button', { name: '查找摘录', exact: true }).click()
  await expect(page.locator('.viewpoint-source-body')).toHaveText(body)
  await expect(page.locator('.discovery-overview').first()).toContainText('SYNTHETIC 完整概括')
  expect(
    await page
      .locator('.zhihu-record')
      .first()
      .evaluate((el) => {
        const title = el.querySelector('h3')!,
          overview = el.querySelector('.discovery-overview')!,
          original = el.querySelector('.viewpoint-full-excerpt')!
        return (
          !!(title.compareDocumentPosition(overview) & Node.DOCUMENT_POSITION_FOLLOWING) &&
          !!(overview.compareDocumentPosition(original) & Node.DOCUMENT_POSITION_FOLLOWING)
        )
      }),
  ).toBe(true)
  await expect(page.locator('.viewpoint-preview')).toHaveCount(0)
  await page.screenshot({
    path: `backend/data/release-review/${info.project.name}-complete-source.png`,
    fullPage: true,
  })
  await page.getByRole('checkbox', { name: /已阅读，选择观点/ }).check()
  await page.getByRole('button', { name: '补全原文', exact: true }).click()
  await page.getByLabel('原文摘录', { exact: true }).fill(body + '\nSYNTHETIC 人工补全文末尾')
  await page.getByRole('checkbox', { name: '我已补充并核对完整原文' }).check()
  await page.getByRole('button', { name: '加入观点清单', exact: true }).click()
  await expect(page.locator('.viewpoint-basket')).toContainText('已选 1 条观点')
  await page.getByRole('button', { name: '带入确认问题', exact: true }).click()
  await expect(page.getByLabel('观点概括', { exact: true })).toHaveValue(/完整概括/)
  await expect(page.getByRole('region', { name: '观点完整概括' })).toContainText(
    'SYNTHETIC 第二项完整依据',
  )
  expect(submitted.sources[0].context.excerpt).toContain('SYNTHETIC 人工补全文末尾')
  expect(submitted.sources[0].context.content_scope).toBe('manual_text')
  expect(outlineCalls).toBe(2) // search once, revised original once; confirmation reuses both
  await page.reload()
  await expect(page.getByRole('region', { name: '观点完整概括' })).toContainText(
    '不能代表全部使用者',
  )
  await page.screenshot({
    path: `backend/data/release-review/${info.project.name}-complete-summary.png`,
    fullPage: true,
  })
  expect(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)).toBe(false)
})

test('failed automatic overview keeps the original and can retry without a second search', async ({
  page,
}) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  await page.route('**/api/zhihu/status', (r) =>
    r.fulfill({ json: { configured: false, enabled: false, daily_limit: 3 } }),
  )
  let searches = 0,
    attempts = 0
  await page.route('**/api/zhihu/search**', (r) => {
    searches++
    return r.fulfill({
      json: {
        items: [
          {
            title: 'SYNTHETIC retry source',
            excerpt: 'SYNTHETIC original must remain',
            source_url: 'https://www.zhihu.com/question/123',
            origin: 'snapshot',
          },
        ],
        mode: 'snapshot',
        notice: 'SYNTHETIC',
      },
    })
  })
  await page.route('**/api/zhihu/outline', (r) => {
    attempts++
    if (attempts === 1)
      return r.fulfill({
        status: 503,
        json: { error: { code: 'SYNTHETIC', message: 'SYNTHETIC AI暂不可用' } },
      })
    const source = r.request().postDataJSON().sources[0]
    return r.fulfill({
      json: {
        items: [
          {
            key: source.key,
            summary: 'SYNTHETIC recovered overview',
            points: [],
            conditions: 'SYNTHETIC',
            caveats: 'SYNTHETIC',
            question: 'SYNTHETIC question',
            search_keyword: 'travel bags',
          },
        ],
        cached: false,
      },
    })
  })
  await page.goto('/workspace?new=1')
  await page.getByLabel('商品或讨论关键词').fill('SYNTHETIC')
  await page.getByRole('button', { name: '查找摘录', exact: true }).click()
  await expect(page.locator('.discovery-overview')).toContainText('SYNTHETIC AI暂不可用')
  await expect(page.locator('.viewpoint-source-body')).toHaveText('SYNTHETIC original must remain')
  await page.getByRole('button', { name: '重试概括', exact: true }).click()
  await expect(page.locator('.discovery-overview')).toContainText('SYNTHETIC recovered overview')
  expect(searches).toBe(1)
  expect(attempts).toBe(2)
})
