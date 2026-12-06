import { test, expect } from '@playwright/test'

test('SYNTHETIC search selection, empty and error states', async ({ page }, info) => {
  await page.request.post('/api/session/login', {
    data: { username: 'owner', password: process.env.E2E_OWNER_PASSWORD || 'LOCAL-UI-CHECK' },
  })
  let calls = 0
  await page.route('**/api/amazon/search', async (route) => {
    calls++
    const keyword = route.request().postDataJSON().keyword
    await route.fulfill(
      keyword === 'error'
        ? {
            status: 429,
            json: {
              error: {
                code: 'MONTHLY_BUDGET_EXCEEDED',
                message: '本月本地采集预算不足，已拒绝发起。',
              },
            },
          }
        : {
            json: {
              products:
                keyword === 'empty'
                  ? []
                  : [
                      {
                        asin: 'B07PVFB73Y',
                        title: '合成搜索样本',
                        url: 'https://www.amazon.com/dp/B07PVFB73Y',
                      },
                    ],
              estimated_record_credits: 0,
            },
          },
    )
  })
  await page.goto('/workspace')
  await page.getByRole('button', { name: '已有想法，直接验证' }).click()
  await page.getByLabel('你想验证什么？').fill('SYNTHETIC question')
  await page.getByRole('button', { name: '确认问题，找证据' }).click()
  await page.locator('.flow-source-options summary').click()
  await page.getByRole('radio', { name: '自动采集 Amazon', exact: true }).check()
  await page.getByLabel('按关键词找商品').fill('synthetic')
  await page.getByRole('button', { name: '搜索商品（最多 2 条）', exact: true }).click()
  await page.getByRole('button', { name: /合成搜索样本 · 选择/ }).click()
  await expect(page.getByLabel('ASIN 或商品链接 *')).toHaveValue('B07PVFB73Y')
  await page.screenshot({
    path: `test-results/${info.project.name}-amazon-search.png`,
    fullPage: true,
  })
  await page.getByLabel('按关键词找商品').fill('empty')
  await page.getByRole('button', { name: '搜索商品（最多 2 条）', exact: true }).click()
  await expect(page.getByText('没有找到可用商品，请调整关键词。')).toBeVisible()
  await page.getByLabel('按关键词找商品').fill('error')
  await page.getByRole('button', { name: '搜索商品（最多 2 条）', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('本月本地采集预算不足')
  expect(calls).toBe(3)
})
