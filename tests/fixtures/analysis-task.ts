export function taskFixture(id: string, request: any) {
  return {
    id,
    status: 'complete',
    stage: 'SYNTHETIC complete',
    created_at: '2026-12-01T00:00:00Z',
    request,
    result: {
      product: {
        asin: 'B07PVFB73Y',
        marketplace: 'US',
        title: request.product_title || 'SYNTHETIC product',
        description: null,
        bullet_points: [],
        url: 'https://www.amazon.com/dp/B07PVFB73Y',
        retrieved_at: '2026-12-01T00:00:00Z',
      },
      collection: {
        returned: request.reviews.length,
        usable: request.reviews.length,
        duplicates: 0,
        missing_fields: {},
        warnings: [],
      },
      source: 'SYNTHETIC browser import',
      retrieved_at: '2026-12-01T00:00:00Z',
      applicability: 'SYNTHETIC contract, not market evidence',
      results: request.hypotheses.map((h: any) => ({
        hypothesis_id: h.id,
        status: 'INSUFFICIENT',
        analysis_kind: 'ai',
        counts: { SUPPORT: 0, OPPOSE: 0, NEUTRAL: request.reviews.length, IRRELEVANT: 0 },
        ai_summary: 'SYNTHETIC result: evidence is insufficient.',
        inference_label: 'SYNTHETIC inference',
        gaps: ['SYNTHETIC gap'],
        questions: ['SYNTHETIC question 1', 'SYNTHETIC question 2', 'SYNTHETIC question 3'],
        copy_a: 'SYNTHETIC A',
        copy_b: 'SYNTHETIC B',
        actions: ['SYNTHETIC action'],
        evidence: request.reviews.map((r: any) => ({
          review: {
            ...r,
            evidence_id: r.review_id,
            marketplace: 'US',
            source: 'amazon_browser_import',
            retrieved_at: '2026-12-01T00:00:00Z',
          },
          judgment: {
            stance: 'NEUTRAL',
            reason: 'SYNTHETIC neutral',
            quote: r.text,
            translation_zh: 'SYNTHETIC translation',
          },
        })),
      })),
    },
  }
}
