import { test, expect } from '@playwright/test'
test('full demo workflow, history persistence and custom input guard', async ({
  page,
  context,
}, info) => {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(e.message))
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /你的出海卖点/ })).toBeVisible()
  await expect(page.getByRole('button', { name: /隔层越多越好/ })).toBeEnabled()
  await page.screenshot({ path: `test-results/${info.project.name}-home.png`, fullPage: true })
  await page.getByRole('link', { name: '查看演示案例', exact: true }).click()
  await expect(page.getByText('有人喜欢分区，也有人只想快速取物。')).toHaveCount(1)
  await expect(page.getByText('暂无原始记录').first()).toBeVisible()
  await page.getByRole('button', { name: '展开英文原文' }).first().click()
  await expect(page.locator('blockquote').first()).toContainText('separate pockets')
  await page.screenshot({ path: `test-results/${info.project.name}-workspace.png`, fullPage: true })
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '验证建议' }).click()
  await page.getByRole('button', { name: '复制访谈问题', exact: true }).click()
  await expect(page.getByRole('status').filter({ hasText: '已复制到剪贴板' })).toBeVisible()
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain('独立隔层')
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  await page.getByRole('button', { name: '选择卖点 3', exact: true }).click()
  await expect(page.getByText('没有足够证据，也是一种重要发现。')).toBeVisible()
  if (info.project.name === 'mobile') {
    await page.getByRole('button', { name: '打开导航' }).click()
  }
  await page.getByRole('link', { name: '历史验证项目', exact: true }).click()
  await expect(page.getByRole('link', { name: '查看项目' })).toHaveCount(1)
  await page.reload()
  await expect(page.getByRole('link', { name: '查看项目' })).toHaveCount(1)
  await page.screenshot({ path: `test-results/${info.project.name}-history.png`, fullPage: true })
  await page.getByRole('link', { name: '查看项目' }).click()
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '产品与假设' }).click()
  await page.getByRole('button', { name: '编辑产品资料', exact: false }).click()
  await page.getByLabel('产品名称', { exact: false }).fill('自定义蓝牙耳机')
  await page.getByRole('button', { name: '开始模拟分析', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('当前演示模式尚不支持真实分析')
  await expect(page.locator('.translation')).toHaveCount(0)
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  )
  expect(errors).toEqual([])
})

test('research citations reveal evidence and homepage preview switches scenarios', async ({
  page,
}, info) => {
  await page.goto('/workspace?demo=1')
  await expect(page.getByRole('button', { name: '查看证据 1', exact: true })).toBeVisible()
  await page.getByRole('button', { name: '查看证据 1', exact: true }).click()
  await expect(page.locator('.evidence-card.focused blockquote')).toContainText('separate pockets')
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.screenshot({
    path: `test-results/${info.project.name}-linked-evidence.png`,
    fullPage: true,
  })
  if (info.project.name === 'mobile') await page.getByRole('tab', { name: '验证建议' }).click()
  await page.locator('.action-check input').first().check()
  await expect(page.locator('.action-progress')).toContainText('1 / 3')
  await page.goto('/')
  await page.getByRole('button', { name: /价格越便宜越有吸引力/ }).click()
  await expect(page.getByText('没有价格对照，当前无法判断。', { exact: true })).toBeVisible()
})

test('storage failure preserves results without claiming a local save', async ({ page }) => {
  await page.addInitScript(() => {
    Storage.prototype.setItem = () => {
      throw new DOMException('Storage unavailable', 'QuotaExceededError')
    }
  })
  await page.goto('/workspace?demo=1')
  await expect(page.locator('.context-save')).toHaveText('分析完成 · 未保存')
  await expect(
    page.getByText('结果已生成，但本地保存失败。请检查浏览器存储权限或历史数据。'),
  ).toHaveCount(1)
  await expect(page.getByText('有人喜欢分区，也有人只想快速取物。')).toBeVisible()
})

test('editing, loading, supported scenario and history recovery', async ({ page }, info) => {
  const mobile = info.project.name === 'mobile'
  await page.goto('/workspace?mode=demo')
  if (mobile)
    await expect(page.getByRole('tab', { name: '产品与假设' })).toHaveAttribute(
      'aria-selected',
      'true',
    )
  await page.getByRole('button', { name: '添加卖点假设' }).click()
  await page.getByLabel('卖点 4 内容').fill('可调节的收纳空间')
  await page.getByRole('button', { name: '删除卖点 4' }).click()
  await expect(page.getByLabel('卖点 4 内容')).toHaveCount(0)
  await page.getByRole('button', { name: '开始模拟分析', exact: true }).click()
  await expect(page.getByText('正在整理模拟证据')).toBeVisible()
  await expect(page.getByText('与假设相关的证据')).toBeVisible()
  await expect(page.locator('.evidence-result-heading .status-badge')).toContainText(
    '有一定证据支持',
  )
  if (mobile) await page.getByRole('tab', { name: '产品与假设' }).click()
  await page.getByRole('button', { name: '编辑产品资料', exact: false }).click()
  await page.getByLabel('产品名称', { exact: false }).fill('')
  await page.getByRole('button', { name: '开始模拟分析', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('请填写产品名称')
  await page.goto('/projects')
  await page.evaluate(() => localStorage.setItem('crosspilot.projects.v1', '{broken'))
  await page.reload()
  await expect(page.getByRole('alert')).toContainText('项目记录暂时无法读取')
  page.once('dialog', (dialog) => dialog.accept())
  await page.getByRole('button', { name: '清除本地记录' }).click()
  await expect(page.getByText('你的第一份验证，还未开始。')).toBeVisible()
  for (const width of [360, 768, 1024]) {
    await page.setViewportSize({ width, height: 900 })
    await page.goto('/workspace?demo=1')
    await expect(page.getByText('不同观点，放在一起看')).toBeVisible()
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
    ).toBe(true)
  }
})
