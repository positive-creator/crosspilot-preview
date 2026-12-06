import { test, expect } from '@playwright/test'
test('legacy demo links open real discovery with no paid calls', async ({ page }) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  const writes: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(r.url())
  })
  for (const path of ['/workspace', '/workspace?demo=1', '/workspace?mode=demo']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { name: '从一条观点开始。' })).toBeVisible()
    expect(await page.locator('body').innerText()).not.toMatch(/模拟|演示|Mock/)
    await expect(page.locator('.finding-summary')).toHaveCount(0)
  }
  expect(writes).toEqual([])
})
