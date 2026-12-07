import test from 'node:test'
import assert from 'node:assert/strict'
import {
  safeZhihuUrl,
  checkedContext,
  discussionDraft,
  checkedSources,
  sourceKey,
} from '../app/services/zhihu'

test('Zhihu citations keep attribution but exclude session parameters and unsafe hosts', () => {
  assert.equal(
    safeZhihuUrl('https://www.zhihu.com/question/123/answer/456?utm_source=api&token=DROP#x'),
    'https://www.zhihu.com/question/123/answer/456?utm_source=api',
  )
  for (const url of [
    'https://zhihu.com.evil.example/question/123',
    'javascript:alert(1)',
    'https://www.zhihu.com/signin',
  ])
    assert.throws(() => safeZhihuUrl(url))
  assert.equal(
    checkedContext({
      title: 'test',
      excerpt: 'test',
      source_url: 'https://evil.example/',
      origin: 'manual',
    }),
    null,
  )
})
test('discussion drafts distinguish sources, unique review count and inference limits', () => {
  const context = checkedContext({
    title: '合成测试',
    excerpt: '合成摘录',
    source_url: 'https://www.zhihu.com/question/123',
    origin: 'manual',
  })!
  const draft = discussionDraft(context, [], [], '合成商品')
  assert.match(draft, /手动摘录/)
  assert.match(draft, /0 条不同的真实评论/)
  assert.match(draft, /知乎观点未计入消费者支持率/)
  assert.match(draft, /未记录，请回原文确认/)
})

test('same URL with different excerpts remains two viewpoints and discussion carries both', () => {
  const first = checkedContext({
    title: 'SYNTHETIC first',
    excerpt: 'SYNTHETIC A',
    source_url: 'https://www.zhihu.com/question/123',
    origin: 'manual',
  })!
  const second = { ...first, excerpt: 'SYNTHETIC B' }
  const sources = checkedSources([first, first, second])
  assert.equal(sources.length, 2)
  assert.notEqual(sourceKey(first), sourceKey(second))
  const draft = discussionDraft(first, [], [], 'SYNTHETIC product', sources)
  assert.match(draft, /SYNTHETIC A/)
  assert.match(draft, /SYNTHETIC B/)
})

test('long sources and structured overview remain complete in the discussion', () => {
  const source = checkedContext({
    title: 'SYNTHETIC long source',
    excerpt: '完整上下文。'.repeat(600) + '尾部限制条件',
    origin: 'manual',
    content_scope: 'manual_text',
    source_url: 'https://www.zhihu.com/question/123',
  })!
  assert.ok(source)
  const draft = discussionDraft(
    source,
    [
      {
        id: 'one',
        text: '问题',
        summary: '完整核心概括',
        sourceKeys: [sourceKey(source)],
        viewpointDetails: { points: ['主要依据'], conditions: '适用人群', caveats: '反例与缺口' },
      },
    ],
    [],
    '商品',
  )
  for (const text of ['尾部限制条件', '完整核心概括', '主要依据', '适用人群', '反例与缺口'])
    assert.ok(draft.includes(text))
})
