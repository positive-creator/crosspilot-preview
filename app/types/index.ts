export type EvidenceStatus = 'supported' | 'refuted' | 'conflict' | 'insufficient'
export interface DecisionTrace {
  state: 'supported' | 'refuted' | 'conflicting' | 'insufficient'
  gate_status: string
  n_total: number
  n_polarized: number
  dedup_clusters: number
  dedup_duplicated: number
  support_interval: { lo: number; hi: number; n: number } | null
  oppose_interval: { lo: number; hi: number; n: number } | null
  dedup_by_card?: Array<{ cluster_id: number; dup_count: number; is_canonical: boolean } | null>
  power_note: string
  limitation: string
}
export interface Product {
  name: string
  description: string
  market: string
  category: string
  channel: string
}
export interface Hypothesis {
  id: string
  text: string
  sourceKeys?: string[]
  summary?: string
  viewpointDetails?: { points: string[]; conditions: string; caveats: string }
  searchKeyword?: string
  scenario?: EvidenceStatus
}
export interface EvidenceLink {
  recordId?: string
  url?: string
}
export interface Evidence {
  analysisKind?: 'ai' | 'system'
  id: string
  original: string
  translation?: string
  source: string
  link: EvidenceLink
  date: string
  language: string
  level: 'L1' | 'L2' | 'L3'
  sample: string
  judgment: 'support' | 'oppose' | 'neutral' | 'irrelevant'
  simulated: boolean
  marketplace?: 'US' | 'DE'
  reviewDomain?: string | null
  rating?: number | null
  verifiedPurchase?: boolean | null
  helpfulVotes?: number | null
  retrievedAt?: string
  reason?: string
  quote?: string
  recordLocator?: string
  missingFields?: string[]
  duplicate?: boolean
}
export interface Experiment {
  questions: string[]
  a: string
  b: string
  actions: string[]
}
export interface AnalysisResult {
  hypothesisId: string
  status: EvidenceStatus
  summary: string
  explanation: string
  evidence: Evidence[]
  gaps: string[]
  experiment: Experiment
  mode?: 'demo' | 'live'
  analysisKind?: 'ai' | 'system'
  counts?: Record<string, number>
  inferenceLabel?: string
  decision?: DecisionTrace | null
}
export interface Project {
  zhihuContexts?: import('./zhihu').ZhihuContext[]
  zhihuContext?: import('./zhihu').ZhihuContext | null
  id: string
  name: string
  product: Product
  hypotheses: Hypothesis[]
  results: AnalysisResult[]
  createdAt: string
  status: 'complete' | 'unsupported'
  mode?: 'demo' | 'live'
  sourceAsin?: string
  marketplace?: 'US' | 'DE'
  taskId?: string
  applicability?: string
  collection?: {
    review_access?:
      'available' | 'login_required' | 'blocked' | 'empty' | 'cached' | 'sister_marketplace' | null
    /** Storefront that actually served the reviews when the requested one was gated. */
    review_source_domain?: string | null
    returned: number
    usable: number
    duplicates: number
    empty: number
    mismatched_asin: number
    mismatched_marketplace?: number
    invalid: number
    missing_fields: Record<string, number>
  }
}
