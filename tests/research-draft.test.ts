import { test, beforeEach } from 'node:test'
import assert from 'node:assert/strict'
import {
  readResearchDraft,
  saveResearchDraft,
  listResearchDrafts,
  type ResearchDraft,
} from '../app/services/researchDraft'
const memory = new Map<string, string>()
Object.defineProperty(globalThis, 'localStorage', {
  value: {
    getItem: (k: string) => memory.get(k) ?? null,
    setItem: (k: string, v: string) => memory.set(k, v),
  },
})
beforeEach(() => memory.clear())
const draft = (id: string): ResearchDraft => ({
  id,
  title: 'SYNTHETIC research',
  step: 3,
  query: 'SYNTHETIC',
  context: {
    title: 'SYNTHETIC source',
    excerpt: 'SYNTHETIC excerpt',
    source_url: 'https://www.zhihu.com/question/123/answer/456',
    origin: 'manual',
  },
  product: { name: '', description: '', market: 'US', category: '', channel: '' },
  hypotheses: [{ id: 'one', text: 'SYNTHETIC question' }],
  asin: '',
  marketplace: 'US',
  sourceMode: 'import',
  reviews: {
    productTitle: '',
    reviews: [
      { text: 'SYNTHETIC unfinished text', sourceUrl: '', title: '', publishedAt: '', rating: '' },
    ],
  },
  taskId: '',
  updatedAt: new Date().toISOString(),
})
test('draft preserves source, one question, partial review input and progress across reads', () => {
  const value = draft('one')
  saveResearchDraft(value)
  assert.deepEqual(readResearchDraft(), value)
})
test('new research preserves older drafts and explicit ID restores the matching source', () => {
  const first = draft('one')
  saveResearchDraft(first)
  saveResearchDraft({ ...draft('two'), step: 2, context: null })
  assert.equal(readResearchDraft()!.id, 'two')
  assert.deepEqual(readResearchDraft('one'), first)
  assert.equal(listResearchDrafts().length, 2)
  assert.equal(readResearchDraft('absent'), null)
})
test('corrupted draft storage is reported and is never overwritten by a new save', () => {
  memory.set('crosspilot.research-drafts.v1', 'broken')
  assert.throws(() => saveResearchDraft(draft('one')))
  assert.equal(memory.get('crosspilot.research-drafts.v1'), 'broken')
})

test('multiple selected excerpts and question associations survive local draft persistence', () => {
  const value = draft('multi')
  value.contexts = [value.context!, { ...value.context!, excerpt: 'SYNTHETIC second excerpt' }]
  value.hypotheses[0]!.sourceKeys = ['source-abc']
  saveResearchDraft(value)
  assert.deepEqual(readResearchDraft('multi')!.contexts, value.contexts)
  assert.deepEqual(readResearchDraft('multi')!.hypotheses[0]!.sourceKeys, ['source-abc'])
})
