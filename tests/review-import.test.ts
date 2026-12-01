import { test } from 'node:test'
import assert from 'node:assert/strict'
import { emptyReview, emptyReviewImport, prepareReviewImport } from '../app/services/reviewImport'

const draft = () => ({
  productTitle: 'SYNTHETIC 商品',
  reviews: [
    {
      ...emptyReview(),
      text: 'SYNTHETIC: I prefer lightweight bags.',
      sourceUrl:
        'https://www.amazon.com/portal/customer-reviews/srp/-/RTEST12345/ref=cm_cr?ie=UTF8&ref_=tracking',
    },
  ],
})

test('review preview preserves original text and strips tracking without mutating the draft', () => {
  const input = draft()
  input.reviews[0]!.publishedAt = '2026-11-20'
  input.reviews[0]!.rating = '4'
  const before = structuredClone(input)
  const ready = prepareReviewImport(
    input,
    'https://www.amazon.com/dp/B07PVFB73Y?ref_=tracking',
    'US',
    2,
  )
  assert.deepEqual(ready.issues, [])
  assert.equal(
    ready.payload!.reviews[0]!.source_url,
    'https://www.amazon.com/gp/customer-reviews/RTEST12345',
  )
  assert.equal(ready.payload!.reviews[0]!.text, input.reviews[0]!.text)
  assert.equal(ready.payload!.reviews[0]!.asin, 'B07PVFB73Y')
  assert.equal(ready.payload!.reviews[0]!.rating, 4)
  assert.equal(ready.payload!.reviews[0]!.verified_purchase, undefined)
  assert.deepEqual(input, before)
})

test('review preview rejects wrong sites, login/product URLs, credentials and session tokens', () => {
  for (const sourceUrl of [
    'https://www.amazon.de/gp/customer-reviews/RTEST12345',
    'https://www.amazon.com/ap/signin?openid.return_to=secret',
    'https://www.amazon.com/dp/B07PVFB73Y',
    'https://user:secret@www.amazon.com/gp/customer-reviews/RTEST12345',
    'https://www.amazon.com/gp/customer-reviews/RTEST12345?csrfT=secret',
    'javascript:alert(1)',
    'https://www.amazon.com.evil.example/gp/customer-reviews/RTEST12345',
  ]) {
    const input = draft()
    input.reviews[0]!.sourceUrl = sourceUrl
    assert.equal(prepareReviewImport(input, 'B07PVFB73Y', 'US', 2).payload, null, sourceUrl)
  }
})

test('review preview rejects duplicates, oversize batches, empty bodies and invalid metadata', () => {
  const input = draft()
  input.reviews.push({ ...input.reviews[0]! })
  assert.match(
    prepareReviewImport(input, 'B07PVFB73Y', 'US', 2)
      .issues.map((i) => i.message)
      .join(' '),
    /重复/,
  )
  assert.match(
    prepareReviewImport(input, 'B07PVFB73Y', 'US', 1)
      .issues.map((i) => i.message)
      .join(' '),
    /数量/,
  )
  input.reviews = [emptyReview()]
  assert.equal(prepareReviewImport(input, 'B07PVFB73Y', 'US', 2).payload, null)
  const dates = draft()
  dates.reviews[0]!.publishedAt = '2026-02-30'
  assert.equal(prepareReviewImport(dates, 'B07PVFB73Y', 'US', 2).payload, null)
  const stars = draft()
  stars.reviews[0]!.rating = '9'
  assert.equal(prepareReviewImport(stars, 'B07PVFB73Y', 'US', 2).payload, null)
  assert.equal(prepareReviewImport(draft(), 'not-an-asin', 'US', 2).payload, null)
  assert.equal(prepareReviewImport(emptyReviewImport(), 'B07PVFB73Y', 'US', 2).payload, null)
})
