export interface ReferenceCard {
  excerpt: string
  source_url: string
  language: string
  published_on: string
  level: 'L2' | 'L3'
  sample_size: number | null
  is_demo_data: boolean
  downgrade_reasons?: string[]
}
export interface ReferenceResponse {
  query: string
  market: string
  cards: ReferenceCard[]
  l2_cards: ReferenceCard[]
  l2_notice: string | null
  total_cards: number
  expanded_queries: string[]
  questions: string[]
  provenance: {
    repository: string
    revision: string
    note: string
    captured_at: string | null
    raw_payload_status: string | null
  }
}
export function validReferenceCard(card: ReferenceCard): boolean {
  return Boolean(
    card &&
    typeof card.excerpt === 'string' &&
    card.excerpt.trim() &&
    typeof card.source_url === 'string' &&
    /^https:\/\//.test(card.source_url) &&
    typeof card.language === 'string' &&
    card.language.trim() &&
    typeof card.published_on === 'string' &&
    /^\d{4}-\d{2}-\d{2}$/.test(card.published_on) &&
    Number.isFinite(Date.parse(card.published_on)) &&
    ['L2', 'L3'].includes(card.level) &&
    card.is_demo_data === false &&
    (card.sample_size === null || (Number.isInteger(card.sample_size) && card.sample_size > 0)),
  )
}
