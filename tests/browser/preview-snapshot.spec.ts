import { test, expect } from '@playwright/test'

test('published real snapshot opens and saves history with GET requests only', async ({
  page,
}, info) => {
  const writes: string[] = []
  page.on('request', (req) => {
    if (req.method() === 'POST') writes.push(req.url())
  })
  await page.goto('/workspace?task=e521b638-a372-4c6d-9da4-b3f6740b8da9')
  await expect(page.getByText('真实采集快照', { exact: true })).toBeVisible()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '证据对照' }).click()
  await expect(page.getByText(/评论采集受限：Amazon 要求登录/).first()).toBeVisible()
  await expect(page.getByText(/已加载真实采集快照并保存到本地历史/)).toBeVisible()
  await expect(page.locator('.evidence-card')).toHaveCount(0)
  await page.screenshot({
    path: `test-results/${info.project.name}-published-snapshot.png`,
    fullPage: true,
  })
  await page.goto('/projects')
  await expect(page.getByRole('link', { name: '查看项目' })).toHaveCount(1)
  expect(writes).toEqual([])
})
