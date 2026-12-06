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
