import { test, expect } from '@playwright/test'

test('custom demo input switches intact to protected live analysis', async ({ page }, info) => {
  // Synthetic API responses only: this test never calls providers.
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: {
        status: 'ok',
        provider_configured: true,
        model_configured: true,
        collection_authorized: true,
        model_authorized: true,
        live_access_required: true,
        max_reviews: 2,
      },
    }),
  )
  let receivedCode = ''
  await page.route('**/api/model/check', (route) => {
    receivedCode = route.request().headers().authorization || ''
    return route.fulfill({ json: { message: '合成测试：模型连接已验证。' } })
  })
  await page.goto('/workspace?mode=demo')
  await expect(page.getByRole('button', { name: '开始模拟分析', exact: true })).toBeEnabled()
  await page.getByRole('button', { name: '添加卖点假设' }).click()
  await page.getByLabel('卖点 4 内容').fill('很便宜')
  await page.getByRole('button', { name: '开始模拟分析', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('当前演示模式尚不支持真实分析')
  await page.getByRole('button', { name: '保留输入，切换真实分析' }).click()
  await expect(page.getByLabel('卖点 4 内容')).toHaveValue('很便宜')
  await page.getByLabel('真实分析访问码').fill('SYNTHETIC-OWNER-CODE')
  await page.getByRole('button', { name: '验证通义千问连接（少量 Token）' }).click()
  await expect(
    page.getByRole('status').filter({ hasText: '合成测试：模型连接已验证。' }),
  ).toBeVisible()
  expect(receivedCode).toBe('Bearer SYNTHETIC-OWNER-CODE')
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain(
    'SYNTHETIC-OWNER-CODE',
  )
  await page.screenshot({
    path: `test-results/${info.project.name}-protected-live.png`,
    fullPage: true,
  })
})
