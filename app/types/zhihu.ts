export interface ZhihuContext {
  title: string
  excerpt: string
  content_scope?: 'api_summary' | 'manual_text' | 'historical_excerpt' | 'unknown'
  source_url: string
  origin: 'live' | 'snapshot' | 'manual'
  retrieved_at?: string | null
  author?: string | null
  content_id?: string | null
}
export interface ZhihuSearchResponse {
  query: string
  mode: 'live' | 'snapshot'
  items: ZhihuContext[]
  cached: boolean
  notice: string
}
export interface ZhihuStatus {
  configured: boolean
  enabled: boolean
  daily_limit: number
  notice: string
}
