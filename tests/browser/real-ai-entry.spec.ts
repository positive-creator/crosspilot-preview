import { test, expect } from '@playwright/test'

test('all legacy demo URLs open an empty real workspace and never call a paid API', async ({
  page,
  request,
}) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  const writes: string[] = []
  page.on('request', (r) => {
    if (r.method() === 'POST') writes.push(new URL(r.url()).pathname)
  })
  for (const path of ['/workspace', '/workspace?demo=1', '/workspace?mode=demo']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { name: '让每一个卖点，都有据可依。' })).toBeVisible()
    await expect(page.getByLabel('ASIN 或商品链接 *', { exact: true })).toHaveValue('')
    for (let n = 1; n <= 3; n++)
      await expect(page.getByLabel(`卖点 ${n} 内容`, { exact: true })).toHaveValue('')
    expect(await page.locator('body').innerText()).not.toMatch(/模拟|演示|Mock/)
    await expect(page.locator('.finding-summary')).toHaveCount(0)
  }
  expect(writes).toEqual([])
})
