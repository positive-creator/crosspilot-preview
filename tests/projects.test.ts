import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readProjects, saveProject } from '../app/services/projects'
import { demoProduct, demoHypotheses, demoResults } from '../app/data/demo'
import type { Project } from '../app/types'
const memory = new Map<string, string>()
Object.defineProperty(globalThis, 'localStorage', {
  value: {
    getItem: (k: string) => memory.get(k) ?? null,
    setItem: (k: string, v: string) => memory.set(k, v),
    removeItem: (k: string) => memory.delete(k),
  },
})
const make = (id: string): Project => ({
  id,
  name: '测试项目',
  product: demoProduct,
  hypotheses: demoHypotheses,
  results: demoResults,
  createdAt: new Date().toISOString(),
  status: 'complete',
})
test('history preserves records, updates in place and retains at most 50 projects', () => {
  assert.deepEqual(readProjects(), [])
  for (let i = 0; i < 52; i++) saveProject(make(String(i)))
  assert.equal(readProjects().length, 50)
  saveProject({ ...make('51'), name: '更新项目' })
  assert.equal(readProjects().length, 50)
  assert.equal(readProjects()[0]!.name, '更新项目')
  assert.equal(readProjects().filter((p) => p.id === '51').length, 1)
})
test('corrupt history is reported instead of silently erased', () => {
  memory.set('crosspilot.projects.v1', '{broken')
  assert.throws(readProjects, /本地项目记录无法解析/)
  assert.equal(memory.get('crosspilot.projects.v1'), '{broken')
  memory.set('crosspilot.projects.v1', '[{"id":"invalid"}]')
  assert.throws(readProjects, /格式异常/)
})
