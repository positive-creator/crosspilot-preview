export interface ApiHealth {
  model_name?: string
  live_access_required?: boolean
  preview_task_id?: string | null
  preview_ai_available?: boolean
  status: string
  provider_configured: boolean
  model_configured: boolean
  collection_authorized: boolean
  model_authorized: boolean
  max_reviews: number
  search_limit?: number
}
export interface ImportedReview {
  asin: string
  review_id: string
  text: string
  source_url: string
  title: string | null
  published_at: string | null
  rating: number | null
  verified_purchase?: boolean | null
  helpful_votes?: number | null
}
export interface ReviewImportPayload {
  product_title: string
  reviews: ImportedReview[]
}
export interface ApiReview {
  review_domain?: string | null
  source?: 'brightdata_amazon' | 'amazon_browser_import'
  evidence_id: string
  review_id: string | null
  asin: string
  marketplace: 'US' | 'DE'
  text: string
  title: string | null
  rating: number | null
  published_at: string | null
  original_date: string | null
  language: string | null
  verified_purchase: boolean | null
  helpful_votes: number | null
  source_url: string | null
  retrieved_at: string
  record_locator: string
  missing_fields: string[]
}
export interface ApiResult {
  product: {
    asin: string
    marketplace: 'US' | 'DE'
    title: string | null
    description: string | null
    bullet_points: string[]
    price: number | null
    currency: string | null
    url: string
    retrieved_at: string
  }
  collection: NonNullable<import('./index').Project['collection']>
  source: string
  retrieved_at: string
  applicability: string
  collection_ids: string[]
  costs: { actual_usd: number | null; billing_verified: boolean; note: string }
  results: Array<{
    hypothesis_id: string
    analysis_kind?: 'ai' | 'system'
    status: 'LIMITED_SUPPORT' | 'REFUTED' | 'CONFLICT' | 'INSUFFICIENT'
    decision?: import('./index').DecisionTrace | null
    counts: Record<string, number>
    evidence: Array<{
      review: ApiReview
      judgment: {
        evidence_id: string
        stance: 'SUPPORT' | 'OPPOSE' | 'NEUTRAL' | 'IRRELEVANT'
        reason: string
        quote: string
        translation_zh: string | null
      }
    }>
    ai_summary: string
    gaps: string[]
    questions: string[]
    copy_a: string
    copy_b: string
    actions: string[]
    inference_label: string
  }>
}
export interface ApiTask {
  created_at: string
  request?: {
    asin_or_url: string
    marketplace: 'US' | 'DE'
    target_market: string
    max_reviews: number
    zhihu_contexts?: import('./zhihu').ZhihuContext[]
    zhihu_context?: import('./zhihu').ZhihuContext | null
    hypotheses: Array<{
      id: string
      text: string
      source_keys?: string[]
      viewpoint_summary?: string | null
      viewpoint_details?: { points: string[]; conditions: string; caveats: string } | null
      search_keyword?: string | null
    }>
  }
  id: string
  status: 'queued' | 'running' | 'complete' | 'failed'
  stage: string
  result: ApiResult | null
  error: { code: string; message: string } | null
}
