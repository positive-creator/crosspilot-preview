import { test } from 'node:test'
import assert from 'node:assert/strict'
import { validReferenceCard } from '../app/types/reference'
import type { ReferenceCard } from '../app/types/reference'
test('reference cards reject absent fields, unsafe links, L1 and mock mixing', () => {
  const card: ReferenceCard = {
    excerpt: 'Synthetic reference snippet',
    source_url: 'https://example.org/source',
    language: 'en',
    published_on: '2026-11-01',
    level: 'L3',
    sample_size: 1,
    is_demo_data: false,
  }
  assert.ok(validReferenceCard(card))
  for (const change of [
    { source_url: 'javascript:alert(1)' },
    { excerpt: '' },
    { published_on: '' },
    { language: '' },
    { sample_size: -1 },
    { level: 'L1' },
    { is_demo_data: true },
  ]) {
    assert.equal(validReferenceCard({ ...card, ...change } as ReferenceCard), false)
  }
})
