import { test, expect } from '@playwright/test'
test('historical reference search shows provenance and handles missing queries', async ({
  page,
}, info) => {
  await page.request.post('/api/session/login', {
    data: { username: 'demo', password: 'CrossPilot2026!' },
  })
  await page.goto('/research')
  await expect(page.getByRole('heading', { name: '中文经验与德国监管资料' })).toBeVisible()
  await expect(page.getByText('原始 API 响应缺失', { exact: false })).toBeVisible()
  await expect(page.getByText('3 条历史摘录 · L2')).toBeVisible()
  await expect(page.getByText('8 条候选 · L3')).toBeVisible()
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
  ).toBeTruthy()
  await page.screenshot({ path: `test-results/${info.project.name}-reference.png`, fullPage: true })
  await page.waitForFunction(() =>
    Boolean(
      (document.querySelector('#__nuxt') as Element & { __vue_app__?: unknown })?.__vue_app__,
    ),
  )
  await page.getByLabel('产品关键词').fill('完全未知的合成产品XYZ')
  await page.getByRole('button', { name: '检索历史资料' }).click()
  await expect(page.getByText('没有可用的中文经验快照。', { exact: false })).toBeVisible()
  await expect(page.getByText('没有命中相关监管记录', { exact: false })).toBeVisible()
})
