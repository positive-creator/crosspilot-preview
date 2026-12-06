import { test, expect } from '@playwright/test'

test('opening the site requires login, test session persists and logout closes access', async ({
  page,
}) => {
  await page.goto('/')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.locator('.app-header')).toHaveCount(0)
  await expect(page.getByText('CrossPilot2026!', { exact: true })).toBeVisible()
  await page.getByLabel('用户名', { exact: true }).fill('demo')
  await page.getByLabel('密码', { exact: true }).fill('wrong-password')
  await page.getByRole('button', { name: '登录并开始验证', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('用户名或密码不正确')
  await page.getByRole('button', { name: '一键填入', exact: true }).click()
  await page.getByRole('button', { name: '登录并开始验证', exact: true }).click()
  await expect(page).toHaveURL(/\/$/)
  await expect(page.getByRole('link', { name: '开始观点验证' })).toBeVisible()
  await page.reload()
  await expect(page.getByText('测试空间', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: '退出', exact: true }).click()
  await expect(page).toHaveURL(/\/login$/)
  await page.goto('/workspace?task=00000000-0000-4000-8000-000000000001')
  await expect(page).toHaveURL(/\/login\?next=/)
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain('CrossPilot2026!')
})

test('SSR redirects every protected surface and ignores an external login destination', async ({
  page,
  request,
}) => {
  for (const path of ['/workspace', '/projects', '/zhihu', '/research', '/embed']) {
    const response = await request.get(path, { maxRedirects: 0 })
    expect(response.status()).toBe(302)
    expect(response.headers().location).toContain('/login')
    expect(await response.text()).not.toContain('真实评论导入')
  }
  await page.goto('/login?next=https://untrusted.example')
  await page.getByRole('button', { name: '一键填入', exact: true }).click()
  await page.getByRole('button', { name: '登录并开始验证', exact: true }).click()
  await expect(page).toHaveURL(/\/$/)
})


test('logging directly into a new research restores the global navigation',async({page})=>{
 await page.goto('/workspace?new=1')
 await expect(page).toHaveURL(/\/login\?next=/)
 await page.getByRole('button',{name:'一键填入',exact:true}).click()
 await page.getByRole('button',{name:'登录并开始验证',exact:true}).click()
 await expect(page).toHaveURL(/\/workspace\?draft=/)
 await expect(page.locator('.desktop-navigation a')).toHaveCount(3)
 await expect(page.locator('main')).toHaveClass('main-shell')
 await expect(page.getByRole('heading',{name:'从一条观点开始。'})).toBeVisible()
})
