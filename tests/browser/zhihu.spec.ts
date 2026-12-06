import { test, expect } from '@playwright/test'
import { taskFixture } from '../fixtures/analysis-task'
const source = {
  title: 'SYNTHETIC source',
  excerpt: 'SYNTHETIC original: compartments can be inconvenient.',
  source_url: 'https://www.zhihu.com/question/123/answer/456',
  origin: 'snapshot',
  author: null,
}
test.beforeEach(async ({ page }) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  await page.route('**/api/zhihu/outline', (r) => {
    const sources = r.request().postDataJSON().sources
    return r.fulfill({
      json: {
        cached: false,
        items: sources.map((v: any, index: number) => ({
          key: v.key,
          summary: 'SYNTHETIC concise viewpoint ' + index,
          question:
            'SYNTHETIC question: ' +
            (v.context.excerpt.includes('second')
              ? 'second viewpoint needs verification across users and conditions'
              : 'first viewpoint'),
          search_keyword: 'travel bags',
        })),
      },
    })
  })
  await page.route('**/api/zhihu/status', (r) =>
    r.fulfill({ json: { configured: false, enabled: false, daily_limit: 3 } }),
  )
  await page.route('**/api/zhihu/search**', (r) =>
    r.fulfill({ json: { items: [source], mode: 'snapshot', notice: 'SYNTHETIC provenance' } }),
  )
})
test('live discovery only searches after explicit submit', async ({ page }) => {
  let writes = 0
  await page.route('**/api/zhihu/status', (r) =>
    r.fulfill({ json: { configured: true, enabled: true, daily_limit: 3 } }),
  )
  await page.route('**/api/zhihu/search**', (r) => {
    writes++
    return r.fulfill({
      json: {
        items: [{ ...source, origin: 'live', author: 'SYNTHETIC author' }],
        mode: 'live',
        cached: false,
        notice: 'SYNTHETIC live',
      },
    })
  })
  await page.goto('/workspace')
  await expect(page.getByRole('button', { name: '知乎实时检索', exact: true })).toHaveClass(
    /active/,
  )
  expect(writes).toBe(0)
  await page.getByLabel('商品或讨论关键词').fill('SYNTHETIC')
  await page.getByRole('button', { name: '检索知乎', exact: true }).click()
  await expect(page.getByText('SYNTHETIC author', { exact: true })).toBeVisible()
  expect(writes).toBe(1)
})
test('source, single question, review input and progress survive refresh; new research keeps old draft', async ({
  page,
}) => {
  const paid: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') paid.push(new URL(r.url()).pathname)
  })
  await page.goto('/workspace')
  await page.getByLabel('商品或讨论关键词').fill('SYNTHETIC')
  await page.getByRole('button', { name: '查找摘录', exact: true }).click()
  await page.getByRole('checkbox', { name: /已阅读，选择观点/ }).check()
  await page.getByRole('button', { name: '带入确认问题' }).click()
  await expect(page.locator('.flow-original')).toHaveText(source.excerpt)
  await expect(page.getByLabel('你想验证什么？')).toHaveValue(/SYNTHETIC question/)
  await page.getByLabel('你想验证什么？').fill('SYNTHETIC single question')
  await page.reload()
  await expect(page.getByLabel('你想验证什么？')).toHaveValue('SYNTHETIC single question')
  await expect(page.locator('.flow-original')).toHaveText(source.excerpt)
  await page.getByRole('button', { name: '确认问题，找证据' }).click()
  await page.getByRole('button', { name: '补充已有评论', exact: true }).click()
  await page.getByLabel('商品链接或 ASIN *', { exact: true }).fill('B07PVFB73Y')
  await page.getByLabel('评论 1 原文 *', { exact: true }).fill('SYNTHETIC unfinished review')
  await page.reload()
  await expect(page.getByLabel('商品链接或 ASIN *', { exact: true })).toHaveValue('B07PVFB73Y')
  await expect(page.getByLabel('评论 1 原文 *', { exact: true })).toHaveValue(
    'SYNTHETIC unfinished review',
  )
  await expect(page.getByRole('button', { name: '开始 AI 对照' })).toBeDisabled()
  const oldUrl = page.url()
  await page.getByRole('button', { name: '新建研究', exact: true }).click()
  await expect(page).not.toHaveURL(oldUrl)
  await page.reload()
  await expect(page.getByRole('heading', { name: '从一条观点开始。' })).toBeVisible()
  await page.goto('/projects')
  await expect(page.locator('.flow-draft-list')).toContainText('SYNTHETIC')
  await page.locator('.flow-draft-list a').first().click()
  await expect(page.getByLabel('评论 1 原文 *', { exact: true })).toHaveValue(
    'SYNTHETIC unfinished review',
  )
  expect(paid).toEqual(['/api/zhihu/outline'])
})
test('manual source rejects unsafe hosts without fetching arbitrary URLs', async ({ page }) => {
  await page.goto('/workspace')
  await page.getByText('我已经有知乎链接，手动添加来源', { exact: true }).click()
  await page.getByLabel('原文标题', { exact: true }).fill('SYNTHETIC manual')
  await page.getByLabel('知乎内容链接', { exact: true }).fill('https://untrusted.example/private')
  await page.getByLabel('原文摘录', { exact: true }).fill('SYNTHETIC excerpt')
  await page.getByRole('button', { name: '加入观点清单' }).click()
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(page.locator('#flow-question')).toHaveCount(0)
})
test('saved real-mode task keeps source attribution and discussion with GET only', async ({
  page,
}) => {
  const id = '00000000-0000-4000-8000-000000000014'
  const request = {
    target_market: 'SYNTHETIC US',
    max_reviews: 1,
    zhihu_context: source,
    hypotheses: [{ id: 'one', text: 'SYNTHETIC single question' }],
    product_title: 'SYNTHETIC product',
    reviews: [
      {
        asin: 'B07PVFB73Y',
        review_id: 'RTESTONE123',
        text: 'SYNTHETIC original',
        source_url: 'https://www.amazon.com/gp/customer-reviews/RTESTONE123',
      },
    ],
  }
  const writes: string[] = []
  await page.route('**/api/analysis/' + id, (r) => r.fulfill({ json: taskFixture(id, request) }))
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  await page.goto('/workspace?task=' + id)
  await expect(page.locator('.finding-summary')).toContainText('SYNTHETIC result')
  await page.getByRole('button', { name: '讨论草稿', exact: true }).click()
  await expect(page.getByLabel('知乎讨论草稿')).toHaveValue(/zhihu\.com\/question\/123/)
  await expect(page.getByLabel('知乎讨论草稿')).toHaveValue(/本批次 1 条/)
  await expect(page.getByLabel('知乎讨论草稿')).toHaveValue(/知乎观点未计入/)
  await page.reload()
  await page.getByRole('button', { name: '讨论草稿', exact: true }).click()
  await expect(page.getByLabel('知乎讨论草稿')).toHaveValue(/SYNTHETIC original/)
  await page.locator('.flow-steps button').nth(1).click()
  await page.getByLabel('你想验证什么？').fill('SYNTHETIC revised saved question')
  await page.reload()
  await expect(page.getByLabel('你想验证什么？')).toHaveValue('SYNTHETIC revised saved question')
  expect(writes).toEqual([])
})

test('a saved pending task resumes by GET without a second model submission', async ({ page }) => {
  const id = '00000000-0000-4000-8000-000000000015'
  const body = {
    target_market: 'SYNTHETIC US',
    max_reviews: 1,
    zhihu_context: source,
    hypotheses: [{ id: 'one', text: 'SYNTHETIC question' }],
    product_title: 'SYNTHETIC product',
    reviews: [
      {
        asin: 'B07PVFB73Y',
        review_id: 'RTESTONE123',
        text: 'SYNTHETIC original',
        source_url: 'https://www.amazon.com/gp/customer-reviews/RTESTONE123',
      },
    ],
  }
  await page.addInitScript(
    ({ id, source }) =>
      localStorage.setItem(
        'crosspilot.research-drafts.v1',
        JSON.stringify({
          version: 1,
          active: 'pending',
          drafts: [
            {
              id: 'pending',
              title: 'SYNTHETIC pending',
              step: 3,
              query: 'SYNTHETIC',
              context: source,
              product: {
                name: '',
                description: '',
                market: 'SYNTHETIC US',
                category: '',
                channel: '',
              },
              hypotheses: [{ id: 'one', text: 'SYNTHETIC question' }],
              asin: 'B07PVFB73Y',
              marketplace: 'US',
              sourceMode: 'import',
              reviews: { productTitle: '', reviews: [] },
              taskId: id,
              updatedAt: '2026-12-01T00:00:00Z',
            },
          ],
        }),
      ),
    { id, source },
  )
  let reads = 0
  const writes: string[] = []
  await page.route('**/api/analysis/' + id, (r) => {
    reads++
    return r.fulfill({
      json:
        reads === 1 ? { id, status: 'running', stage: 'SYNTHETIC pending' } : taskFixture(id, body),
    })
  })
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  await page.goto('/workspace')
  await expect(page.locator('.finding-summary')).toContainText('SYNTHETIC result')
  expect(reads).toBe(2)
  expect(writes).toEqual([])
})

test('read checkboxes aggregate across searches and keep source-question-result links', async ({
  page,
}) => {
  const second = {
    ...source,
    title: 'SYNTHETIC second',
    excerpt: 'SYNTHETIC second excerpt ' + '需要核对的具体观点'.repeat(20),
    source_url: 'https://www.zhihu.com/question/999',
  }
  let query = 0
  await page.route('**/api/zhihu/search**', (r) =>
    r.fulfill({
      json: { items: [query++ ? second : source], mode: 'snapshot', notice: 'SYNTHETIC' },
    }),
  )
  await page.goto('/workspace?new=1')
  await page.getByLabel('商品或讨论关键词').fill('SYNTHETIC first')
  await page.getByRole('button', { name: '查找摘录', exact: true }).click()
  await page.getByRole('checkbox', { name: /已阅读，选择观点/ }).check()
  await expect(page.locator('#flow-question')).toHaveCount(0)
  await page.getByLabel('商品或讨论关键词').fill('SYNTHETIC second')
  await page.getByRole('button', { name: '查找摘录', exact: true }).click()
  await page.getByRole('checkbox', { name: /已阅读，选择观点/ }).check()
  await expect(page.locator('.viewpoint-basket')).toContainText('已选 2 条观点')
  await page.reload()
  await expect(page.locator('.viewpoint-basket')).toContainText('已选 2 条观点')
  await page.getByRole('button', { name: '带入确认问题' }).click()
  await expect(page.locator('.flow-original')).toHaveCount(2)
  await expect(page.getByLabel('验证问题 2', { exact: true })).toHaveValue(/second viewpoint/)
  await expect
    .poll(() =>
      page
        .getByLabel('验证问题 2', { exact: true })
        .evaluate((field) => field.scrollHeight <= field.clientHeight),
    )
    .toBe(true)
  await page.getByLabel('你想验证什么？').fill('SYNTHETIC first confirmed')
  await page.getByLabel('验证问题 2', { exact: true }).fill('SYNTHETIC second confirmed')
  await page.getByRole('button', { name: '重新选观点' }).click()
  await page.getByRole('button', { name: '带入确认问题' }).click()
  await expect(page.getByLabel('你想验证什么？')).toHaveValue('SYNTHETIC first confirmed')
  await page.getByRole('button', { name: '确认问题，找证据' }).click()
  await page.getByRole('button', { name: '补充已有评论', exact: true }).click()
  const id = '00000000-0000-4000-8000-000000000099'
  let submitted: any
  await page.route('**/api/analysis/import', (r) => {
    submitted = r.request().postDataJSON()
    return r.fulfill({ status: 202, json: { id, status: 'queued', stage: 'SYNTHETIC' } })
  })
  await page.route('**/api/analysis/' + id, (r) => r.fulfill({ json: taskFixture(id, submitted) }))
  await page.getByLabel('商品链接或 ASIN *', { exact: true }).fill('B07PVFB73Y')
  await page.getByLabel('商品名称 *', { exact: true }).fill('SYNTHETIC product')
  await page.getByLabel('评论 1 原文 *', { exact: true }).fill('SYNTHETIC exact original')
  await page
    .getByLabel('评论 1 来源链接 *', { exact: true })
    .fill('https://www.amazon.com/gp/customer-reviews/RTESTONE123')
  await page.getByRole('button', { name: '预览评论', exact: true }).click()
  await page.getByRole('checkbox', { name: /这些评论来自所选商品/ }).check()
  await page.getByRole('button', { name: '确认导入 1 条评论' }).click()
  await page.getByRole('button', { name: '开始 AI 对照' }).click()
  await expect(page.locator('.finding-summary')).toBeVisible()
  expect(submitted.zhihu_contexts).toHaveLength(2)
  expect(submitted.hypotheses[0].source_keys).toHaveLength(1)
  await page.getByRole('button', { name: '讨论草稿', exact: true }).click()
  await expect(page.getByLabel('知乎讨论草稿')).toHaveValue(/SYNTHETIC second excerpt/)
  await page.reload()
  await page.getByRole('button', { name: '讨论草稿', exact: true }).click()
  await expect(page.getByLabel('知乎讨论草稿')).toHaveValue(/SYNTHETIC second excerpt/)
})

test('link identification fills only verified returned content and failure preserves user text', async ({
  page,
}) => {
  await page.route('**/api/zhihu/resolve', (r) =>
    r.fulfill({ json: { item: { ...source, origin: 'live' }, notice: 'SYNTHETIC exact match' } }),
  )
  await page.goto('/workspace?new=1')
  await page.getByText('我已经有知乎链接，手动添加来源', { exact: true }).click()
  await page.getByLabel('知乎内容链接', { exact: true }).fill(source.source_url)
  await page.getByRole('button', { name: '识别链接并填充' }).click()
  await expect(page.getByLabel('原文摘录', { exact: true })).toHaveValue(source.excerpt)
  await page.getByRole('button', { name: '加入观点清单' }).click()
  await expect(page.locator('.viewpoint-basket')).toContainText('已选 1 条观点')
  await page.route('**/api/zhihu/resolve', (r) =>
    r.fulfill({
      status: 404,
      json: { error: { code: 'ZHIHU_LINK_NOT_FOUND', message: 'SYNTHETIC source not available' } },
    }),
  )
  await page.getByLabel('原文摘录', { exact: true }).fill('SYNTHETIC user edit')
  await page.getByLabel('知乎内容链接', { exact: true }).fill('https://www.zhihu.com/question/999')
  await page.getByRole('button', { name: '识别链接并填充' }).click()
  await expect(page.getByRole('alert')).toContainText('SYNTHETIC source not available')
  await expect(page.getByLabel('原文摘录', { exact: true })).toHaveValue('SYNTHETIC user edit')
})
