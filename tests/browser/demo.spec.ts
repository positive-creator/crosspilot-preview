import { test, expect } from '@playwright/test'

test('public film plays and chapter controls seek without a login', async ({ page }) => {
  await page.route('**/api/session', (route) => route.fulfill({ json: { authenticated: false } }))
  await page.goto('/demo')
  await expect(page).toHaveURL(/\/demo$/)
  await expect(page.getByRole('heading', { name: '从知乎观点，到海外市场验证。' })).toBeVisible()
  const player = page.locator('video')
  await expect
    .poll(() => player.evaluate((video: HTMLVideoElement) => video.readyState))
    .toBeGreaterThan(0)
  await expect
    .poll(() => player.evaluate((video: HTMLVideoElement) => video.duration))
    .toBeGreaterThan(268)
  await page.getByRole('button', { name: '01:41 确认问题' }).click()
  await expect
    .poll(() => player.evaluate((video: HTMLVideoElement) => video.currentTime))
    .toBeGreaterThanOrEqual(100)
  await expect.poll(() => player.evaluate((video: HTMLVideoElement) => video.paused)).toBe(false)
  await expect(page.getByRole('button', { name: '01:41 确认问题' })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  await page.getByRole('button', { name: '从头观看' }).click()
  await expect
    .poll(() => player.evaluate((video: HTMLVideoElement) => video.currentTime))
    .toBeLessThan(3)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await expect(page.getByRole('link', { name: '进入工作台' })).toHaveAttribute('href', '/workspace')
})

test('film loading failure provides retry and Zhihu fallback', async ({ page }) => {
  await page.route('**/api/session', (route) => route.fulfill({ json: { authenticated: false } }))
  await page.route('**/demo-video', (route) => route.abort())
  await page.goto('/demo')
  await expect(page.getByRole('alert')).toContainText('视频暂时未能加载')
  await expect(page.getByRole('button', { name: '重新加载' })).toBeVisible()
  await expect(page.getByRole('link', { name: '在知乎观看' })).toHaveAttribute(
    'href',
    'https://zhuanlan.zhihu.com/p/2113201041298793917',
  )
  await page.unroute('**/demo-video')
  await page.getByRole('button', { name: '重新加载' }).click()
  await expect
    .poll(() => page.locator('video').evaluate((video: HTMLVideoElement) => video.readyState))
    .toBeGreaterThan(0)
  await expect(page.getByRole('alert')).toHaveCount(0)
  await page.getByRole('link', { name: '进入工作台' }).click()
  await expect(page).toHaveURL(/\/login\?next=/)
})

test('film serves bounded ranges and rejects invalid ranges', async ({ request }) => {
  const slice = await request.get('/demo-video', { headers: { Range: 'bytes=1000-1999' } })
  expect(slice.status()).toBe(206)
  expect(slice.headers()['content-range']).toBe('bytes 1000-1999/21062986')
  expect((await slice.body()).byteLength).toBe(1000)
  const invalid = await request.get('/demo-video', { headers: { Range: 'bytes=21062986-' } })
  expect(invalid.status()).toBe(416)
  const head = await request.head('/demo-video')
  expect(head.status()).toBe(200)
  expect(head.headers()['content-length']).toBe('21062986')
  expect(head.headers()['accept-ranges']).toBe('bytes')
})
