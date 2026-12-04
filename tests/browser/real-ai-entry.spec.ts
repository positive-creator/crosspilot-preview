import { test, expect } from '@playwright/test'
test('ordinary workspace opens real AI import without triggering paid operations', async ({
  page,
}, info) => {
  const writes: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: {
        status: 'ok',
        model_name: 'qwen4-max',
        model_configured: true,
        model_authorized: true,
        live_access_required: true,
        max_reviews: 2,
      },
    }),
  )
  await page.goto('/workspace')
  await expect(page.getByRole('button', { name: '真实分析模式', exact: true })).toHaveClass(
    /active/,
  )
  await expect(page.getByRole('radio', { name: '粘贴真实评论', exact: true })).toBeChecked()
  await expect(page.getByText('模型：已配置 · qwen4-max', { exact: true })).toBeVisible()
  await expect(page.getByLabel('ASIN 或商品链接 *', { exact: true })).toHaveValue('')
  await expect(page.getByRole('button', { name: '开始模拟分析', exact: true })).toHaveCount(0)
  expect(writes).toEqual([])
  await page.screenshot({
    path: `backend/data/ai-entry-ui/${info.project.name}-real-entry.png`,
    fullPage: true,
  })
})
test('demo has a nearby real AI action that keeps edited hypotheses', async ({ page }, info) => {
  const writes: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: {
        status: 'ok',
        model_name: 'qwen4-max',
        model_configured: true,
        model_authorized: true,
        max_reviews: 2,
      },
    }),
  )
  await page.goto('/workspace?mode=demo')
  await page.getByRole('button', { name: '添加卖点假设' }).click()
  await page.getByLabel('卖点 4 内容').fill('合成测试：轻便更重要')
  await page.screenshot({
    path: `backend/data/ai-entry-ui/${info.project.name}-demo-action.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: '改用真实 AI 分析', exact: true }).click()
  await expect(page.getByLabel('卖点 4 内容')).toHaveValue('合成测试：轻便更重要')
  await expect(page.getByRole('radio', { name: '粘贴真实评论', exact: true })).toBeChecked()
  expect(writes).toEqual([])
})
