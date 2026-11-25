import { test } from 'node:test'
import assert from 'node:assert/strict'
import { demoProduct, demoHypotheses, demoResults } from '../app/data/demo'
import { matchesDemo, mockAnalysisService, UnsupportedDemoError } from '../app/services/analysis'
import { snapshotDto } from '../app/services/serialization'
import { reactive } from 'vue'

test('filtered reactive hypotheses serialize after adding and deleting a hypothesis', () => {
  const hypotheses = reactive([...structuredClone(demoHypotheses), { id: 'custom', text: 'test' }])
  const filtered = hypotheses.filter((h) => h.id !== 'custom')
  const payload = snapshotDto(filtered)
  assert.doesNotThrow(() => structuredClone(payload))
  assert.equal(matchesDemo(demoProduct, payload), true)
})

test('custom products and edited hypotheses never receive fixed demo conclusions', async () => {
  assert.equal(matchesDemo({ ...demoProduct, name: '蓝牙耳机' }, demoHypotheses), false)
  assert.equal(matchesDemo({ ...demoProduct, market: '德国消费者' }, demoHypotheses), false)
  assert.equal(matchesDemo(demoProduct, [{ ...demoHypotheses[0]!, text: '超长续航' }]), false)
  assert.equal(matchesDemo(demoProduct, []), false)
  await assert.rejects(
    mockAnalysisService.analyze({ ...demoProduct, description: '全新产品描述' }, demoHypotheses),
    UnsupportedDemoError,
  )
})
test('the three scenarios disclose sample limits, mock provenance and actionable experiments', () => {
  assert.deepEqual(
    demoResults.map((r) => r.status),
    ['supported', 'conflict', 'insufficient'],
  )
  for (const r of demoResults) {
    assert.equal(r.experiment.questions.length, 3)
    assert.ok(r.gaps.length)
    for (const e of r.evidence) {
      assert.equal(e.simulated, true)
      assert.match(e.source, /模拟示例/)
      assert.equal(e.link.url, undefined)
      assert.ok(e.sample)
    }
  }
  assert.ok(demoResults[1]!.evidence.some((e) => e.judgment === 'support'))
  assert.ok(demoResults[1]!.evidence.some((e) => e.judgment === 'oppose'))
  assert.equal(demoResults[2]!.evidence.length, 0)
})
test('valid subset returns only the selected demo hypotheses and independent data', async () => {
  const results = await mockAnalysisService.analyze(demoProduct, [demoHypotheses[0]!])
  assert.equal(results.length, 1)
  assert.equal(results[0]!.hypothesisId, 'capacity')
  results[0]!.summary = 'modified'
  assert.notEqual(demoResults[0]!.summary, 'modified')
})
