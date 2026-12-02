import test from 'node:test'
import assert from 'node:assert/strict'
import { safeZhihuUrl, checkedContext, discussionDraft } from '../app/services/zhihu'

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
