import { test } from 'node:test'
import assert from 'node:assert/strict'
import { adaptResults } from '../app/services/api'
import type { ApiResult } from '../app/types/api'

test('SYNTHETIC API mapping preserves missing provenance and neutral stance', () => {
  const result = {
    collection: { usable: 1 },
    results: [
      {
        hypothesis_id: 'capacity',
        status: 'INSUFFICIENT',
        counts: { NEUTRAL: 1 },
        evidence: [
          {
            review: {
              evidence_id: 'SYNTHETIC',
              text: 'SYNTHETIC neutral text',
              review_id: null,
              source_url: null,
              language: null,
              published_at: null,
              original_date: null,
              marketplace: 'US',
              rating: null,
              verified_purchase: null,
              helpful_votes: null,
              retrieved_at: '2026-11-20',
              record_locator: 'SYNTHETIC:0',
              missing_fields: ['language'],
            },
            judgment: {
              stance: 'NEUTRAL',
              reason: '合成理由',
              quote: 'SYNTHETIC',
              translation_zh: '合成中文翻译',
            },
          },
        ],
        ai_summary: '合成测试',
        inference_label: '合成推断',
        gaps: ['样本不足'],
        questions: ['1', '2', '3'],
        copy_a: '待测试A',
        copy_b: '待测试B',
        actions: ['合成行动'],
      },
    ],
  } as unknown as ApiResult
  const mapped = adaptResults(result)[0]!
  assert.equal(mapped.status, 'insufficient')
  assert.equal(mapped.evidence[0]!.judgment, 'neutral')
  assert.equal(mapped.evidence[0]!.link.url, undefined)
  assert.equal(mapped.evidence[0]!.marketplace, 'US')
  assert.equal(mapped.evidence[0]!.rating, null)
  assert.equal(mapped.evidence[0]!.language, '语言未提供')
  result.results[0]!.status = 'REFUTED'
  assert.equal(adaptResults(result)[0]!.status, 'refuted')
})
