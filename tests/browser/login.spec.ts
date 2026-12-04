import { test, expect } from '@playwright/test'

test('public test credentials log in, persist across reload and log out without a provider key', async ({
  page,
}, info) => {
  let loggedIn = false
  const bodies: any[] = []
  const session = () => ({
    authenticated: loggedIn,
    role: loggedIn ? 'demo' : null,
    username: loggedIn ? 'demo' : null,
    demo_model_daily_limit: 3,
    demo_model_remaining: 3,
  })
  await page.route('**/api/session', (r) => r.fulfill({ json: session() }))
  await page.route('**/api/session/login', (r) => {
    const body = r.request().postDataJSON()
    bodies.push(body)
    if (body.username === 'demo' && body.password === 'CrossPilot2026!') {
      loggedIn = true
      return r.fulfill({ json: session() })
    }
    return r.fulfill({
      status: 401,
      json: { error: { message: '用户名或密码不正确，请检查后重试。' } },
    })
  })
  await page.route('**/api/session/logout', (r) => {
    loggedIn = false
    return r.fulfill({ json: { authenticated: false } })
  })
  await page.route('**/api/zhihu/status', (r) =>
    r.fulfill({ json: { configured: true, enabled: true, daily_limit: 3 } }),
  )
  await page.route('**/api/health', (r) =>
    r.fulfill({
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
  await page.goto('/login?next=/workspace')
  await expect(page.getByRole('heading', { name: '登录出海工作台' })).toBeVisible()
  await expect(page.getByText('CrossPilot2026!', { exact: true })).toBeVisible()
  await expect(page.locator('.app-header')).toHaveCount(0)
  await expect(page.getByRole('button', { name: '登录并开始验证', exact: true })).toBeEnabled()
  await page.screenshot({
    path: `backend/data/login-ui/${info.project.name}-login.png`,
    fullPage: true,
  })
  await page.getByLabel('用户名', { exact: true }).fill('demo')
  await page.getByLabel('密码', { exact: true }).fill('wrong-password')
  await page.getByRole('button', { name: '登录并开始验证', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('用户名或密码不正确')
  await page.getByRole('button', { name: '一键填入', exact: true }).click()
  await expect(page.getByLabel('密码', { exact: true })).toHaveValue('CrossPilot2026!')
  await page.getByRole('button', { name: '显示密码', exact: true }).click()
  await expect(page.getByLabel('密码', { exact: true })).toHaveAttribute('type', 'text')
  await page.getByRole('button', { name: '登录并开始验证', exact: true }).click()
  await expect(page).toHaveURL(/\/workspace$/)
  await expect(page.getByText('测试空间', { exact: true })).toBeVisible()
  await expect(page.getByText(/已登录测试账号/)).toBeVisible()
  await expect(page.getByLabel('真实分析访问码', { exact: false })).toHaveCount(0)
  await page.reload()
  await expect(page.getByText('测试空间', { exact: true })).toBeVisible()
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain('CrossPilot2026!')
  expect(bodies).toHaveLength(2)
  await page.screenshot({
    path: `backend/data/login-ui/${info.project.name}-signed-in.png`,
    fullPage: true,
  })
  await page.getByRole('button', { name: '退出', exact: true }).click()
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByRole('heading', { name: '登录出海工作台' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
})

test('login cannot redirect to an external address', async ({ page }) => {
  await page.route('**/api/session', (r) =>
    r.fulfill({
      json: {
        authenticated: false,
        role: null,
        username: null,
        demo_model_daily_limit: 3,
        demo_model_remaining: 3,
      },
    }),
  )
  await page.route('**/api/session/login', (r) =>
    r.fulfill({
      json: {
        authenticated: true,
        role: 'demo',
        username: 'demo',
        demo_model_daily_limit: 3,
        demo_model_remaining: 3,
      },
    }),
  )
  await page.route('**/api/zhihu/status', (r) =>
    r.fulfill({ json: { configured: true, enabled: true, daily_limit: 3 } }),
  )
  await page.goto('/login?next=https://untrusted.example')
  await page.getByRole('button', { name: '一键填入', exact: true }).click()
  await page.getByRole('button', { name: '登录并开始验证', exact: true }).click()
  await expect(page).toHaveURL(/\/zhihu$/)
})
