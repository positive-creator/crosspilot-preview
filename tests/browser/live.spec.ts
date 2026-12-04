import { test, expect } from '@playwright/test'

test('real frontend and FastAPI report missing credentials without mock fallback', async ({
  page,
}, info) => {
  await page.goto('/workspace?mode=demo')
  await expect(page.getByRole('button', { name: '开始模拟分析', exact: true })).toBeEnabled()
  await page.getByRole('button', { name: '真实分析模式', exact: true }).click()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  if (await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).isVisible()) {
    await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).check()
    await page.getByLabel('ASIN 或商品链接 *', { exact: true }).fill('B07PVFB73Y')
  }
  await expect(page.getByText('数据源：未配置')).toBeVisible()
  await expect(page.getByText('模型：未配置')).toBeVisible()
  await page.getByRole('button', { name: '开始真实分析', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('Amazon 数据源未配置')
  await expect(page.locator('.evidence-card')).toHaveCount(0)
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.screenshot({
    path: `test-results/${info.project.name}-live-unconfigured.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: '演示模式', exact: true }).click()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  if (await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).isVisible()) {
    await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).check()
    await page.getByLabel('ASIN 或商品链接 *', { exact: true }).fill('B07PVFB73Y')
  }
  await page.getByRole('button', { name: '开始模拟分析', exact: true }).click()
  await expect(page.getByText('与假设相关的证据')).toBeVisible()
})

test('SYNTHETIC API contract fixture renders provenance and never relabels neutral as opposition', async ({
  page,
}, info) => {
  // Explicit synthetic fixture. This test is NOT a successful real collection acceptance.
  const id = '00000000-0000-4000-8000-000000000001'
  const item = {
    review: {
      evidence_id: 'SYNTHETIC-REVIEW',
      review_id: null,
      asin: 'B07PVFB73Y',
      marketplace: 'US',
      text: 'SYNTHETIC TEST: The zipper broke.',
      title: null,
      rating: null,
      published_at: null,
      original_date: null,
      language: null,
      verified_purchase: null,
      helpful_votes: null,
      source_url: null,
      retrieved_at: '2026-11-20T00:00:00Z',
      record_locator: 'sd_SYNTHETIC:row:0',
      missing_fields: ['language', 'source_url'],
    },
    judgment: {
      evidence_id: 'SYNTHETIC-REVIEW',
      stance: 'IRRELEVANT',
      reason: '合成联调：仅讨论拉链，不构成容量反对证据。',
      quote: '',
      translation_zh: null,
    },
  }
  const result = {
    product: {
      asin: 'B07PVFB73Y',
      marketplace: 'US',
      title: '合成联调样本（非真实采集）',
      description: null,
      bullet_points: [],
      price: null,
      currency: null,
      url: 'https://www.amazon.com/dp/B07PVFB73Y',
      retrieved_at: '2026-11-20T00:00:00Z',
    },
    collection: {
      returned: 2,
      usable: 2,
      duplicates: 0,
      empty: 0,
      mismatched_asin: 0,
      invalid: 0,
      missing_fields: { language: 1 },
    },
    source: '合成 API 契约样本',
    retrieved_at: '2026-11-20T00:00:00Z',
    applicability: '合成测试数据，不代表美国或德国消费者。',
    collection_ids: ['sd_SYNTHETIC'],
    costs: { actual_usd: 0, billing_verified: false, note: '合成测试未产生调用' },
    results: [
      {
        hypothesis_id: 'capacity',
        status: 'INSUFFICIENT',
        decision: {
          state: 'insufficient',
          gate_status: 'no_polarized',
          n_total: 2,
          n_l1: 2,
          n_polarized: 0,
          n_insufficient: 2,
          dedup_clusters: 2,
          dedup_duplicated: 0,
          support_interval: null,
          oppose_interval: null,
          power_note: '去重后有极性样本 0 低于门禁 30，按口径强制 insufficient。',
          limitation: '区间仅描述这批非随机样本的立场比例，不能证明目标市场整体偏好。',
        },
        counts: { SUPPORT: 0, OPPOSE: 0, NEUTRAL: 1, IRRELEVANT: 1 },
        evidence: [
          item,
          {
            review: {
              ...item.review,
              evidence_id: 'SYNTHETIC-NEUTRAL',
              text: 'I travel once a year. The size is fine.',
              record_locator: 'sd_SYNTHETIC:row:1',
            },
            judgment: {
              evidence_id: 'SYNTHETIC-NEUTRAL',
              stance: 'NEUTRAL',
              reason: '合成联调：尺寸尚可，没有越大越好的偏好。',
              quote: 'The size is fine.',
              translation_zh: '尺寸尚可。',
            },
          },
        ],
        ai_summary: '合成联调：没有讨论容量的证据。',
        gaps: ['合成样本不能作为市场证据。'],
        questions: ['实际装什么？', '如何选择尺寸？', '最近的收纳经历？'],
        copy_a: '合成待测试文案 A',
        copy_b: '合成待测试文案 B',
        actions: ['采集授权真实样本。'],
        inference_label: '合成联调输出，非真实模型结论。',
      },
    ],
  }
  await page.route('**/api/analysis', (route) =>
    route.fulfill({
      status: 202,
      json: { id, status: 'queued', stage: '合成联调排队', result: null, error: null },
    }),
  )
  await page.route(`**/api/analysis/${id}`, (route) =>
    route.fulfill({ json: { id, status: 'complete', stage: '合成联调完成', result, error: null } }),
  )
  await page.goto('/workspace?mode=demo')
  await expect(page.getByRole('button', { name: '开始模拟分析', exact: true })).toBeEnabled()
  await page.getByRole('button', { name: '真实分析模式', exact: true }).click()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  if (await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).isVisible()) {
    await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).check()
    await page.getByLabel('ASIN 或商品链接 *', { exact: true }).fill('B07PVFB73Y')
  }
  await page.getByRole('button', { name: '开始真实分析', exact: true }).click()
  await expect(page.getByText('尺寸尚可。', { exact: true })).toBeVisible()
  await page.locator('.decision-trace summary').click()
  await expect(page.locator('.decision-trace')).toContainText('低于门禁 30')
  await page.screenshot({ path: `test-results/${info.project.name}-decision.png`, fullPage: true })
  await page.getByRole('button', { name: '不相关（1）', exact: true }).click()
  await expect(page.getByText('合成联调：仅讨论拉链，不构成容量反对证据。')).toBeVisible()
  await page.locator('.record-details summary').click()
  await expect(page.getByText('原始评论标识：暂无原始记录')).toBeVisible()
  await page.getByRole('button', { name: '查看证据 1', exact: true }).click()
  await expect(page.locator('.evidence-card.focused blockquote')).toContainText('The size is fine.')
  await expect(page.locator('.evidence-card.focused blockquote mark')).toHaveText(
    'The size is fine.',
  )
  await expect(page.locator('.evidence-card.focused')).toContainText('评论者所在地与国籍未验证')
  await expect(page.getByText('合成联调：仅讨论拉链，不构成容量反对证据。')).toHaveCount(0)
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '验证建议' }).click()
  await expect(page.getByText('合成待测试文案 A', { exact: true })).toBeVisible()
  await expect(page.getByText('待测试文案 · 尚未验证效果，正式测试前需本地化。')).toBeVisible()
})
