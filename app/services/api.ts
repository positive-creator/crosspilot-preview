import type { AnalysisResult, Hypothesis } from '../types'
import type { ApiHealth, ApiResult, ApiTask, ReviewImportPayload } from '../types/api'
import type { ZhihuContext, ZhihuSearchResponse, ZhihuStatus } from '../types/zhihu'

export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public taskId?: string,
  ) {
    super(message)
  }
}
// Relative URL through Nuxt's server proxy; no API keys are exposed to the browser.
const API = '/api'
let liveAccessCode = ''
// Keep the owner's code in memory only, never in URLs, history or local storage.
export function setLiveAccessCode(value: string) {
  liveAccessCode = value.trim()
}
async function request<T>(path: string, init: RequestInit = {}, timeoutMs = 20000): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const headers = new Headers(init.headers)
    if (init.method === 'POST' && liveAccessCode)
      headers.set('Authorization', `Bearer ${liveAccessCode}`)
    const response = await fetch(API + path, { ...init, headers, signal: controller.signal })
    const payload = await response.json().catch(() => null)
    if (!response.ok)
      throw new ApiError(
        payload?.error?.message || '后端请求失败，请检查服务是否启动。',
        payload?.error?.code || `HTTP_${response.status}`,
      )
    if (!payload || typeof payload !== 'object')
      throw new ApiError('后端返回了无效数据。', 'INVALID_RESPONSE')
    return payload as T
  } catch (error) {
    if (error instanceof ApiError) throw error
    throw new ApiError(
      '无法连接后端或请求超时。若已创建任务，请先查询任务状态，不要重复提交。',
      'NETWORK_ERROR',
    )
  } finally {
    clearTimeout(timer)
  }
}
export interface ReadyProduct {
  asin: string
  marketplace: 'US' | 'DE'
  title: string
  url: string
  review_count: number
  retrieved_at: string
  source: string
}
export const fetchReadyProducts = () =>
  request<{ products: ReadyProduct[] }>('/amazon/ready-products')
export const fetchCollectionBudget = () =>
  request<{ remaining_local_budget: number; monthly_limit: number }>('/amazon/budget')
export const fetchHealth = () => request<ApiHealth>('/health')
export const fetchZhihuStatus = () => request<ZhihuStatus>('/zhihu/status')
export const searchZhihuSnapshot = (query: string) =>
  request<ZhihuSearchResponse>(`/zhihu/search?query=${encodeURIComponent(query)}`)
export const searchZhihuLive = (query: string) =>
  request<ZhihuSearchResponse>(
    '/zhihu/search',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query }),
    },
    30000,
  )
export const resolveZhihuLink = (url: string) =>
  request<{ item: ZhihuContext; notice: string }>(
    '/zhihu/resolve',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    },
    45000,
  )
export interface ViewpointOutline {
  key: string
  summary: string
  points?: string[]
  conditions?: string
  caveats?: string
  question: string
  search_keyword: string
}
export const outlineViewpoints = (sources: Array<{ key: string; context: ZhihuContext }>) =>
  request<{ items: ViewpointOutline[]; cached: boolean }>(
    '/zhihu/outline',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sources }),
    },
    105000,
  )
export const checkModelConnection = () =>
  request<{ message: string }>('/model/check', { method: 'POST' }, 100000)
export const fetchAnalysisTask = (id: string) =>
  request<ApiTask>(`/analysis/${encodeURIComponent(id)}`)
export interface AmazonSearchResult {
  products: Array<{ asin: string; title: string | null; url: string }>
  estimated_record_credits: number
}
export const searchAmazon = (keyword: string, marketplace: 'US' | 'DE') =>
  request<AmazonSearchResult>(
    '/amazon/search',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ keyword, marketplace, limit: 2 }),
    },
    300000,
  )
export async function analyzeAmazon(
  input: {
    asin_or_url: string
    marketplace: 'US' | 'DE'
    target_market: string
    hypotheses: Hypothesis[]
    max_reviews: number
    zhihu_contexts?: ZhihuContext[]
    zhihu_context?: ZhihuContext | null
  },
  progress: (task: ApiTask) => void,
  imported?: ReviewImportPayload | null,
): Promise<ApiTask> {
  let task = await request<ApiTask>(imported ? '/analysis/import' : '/analysis', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      ...input,
      ...(imported || {}),
      hypotheses: input.hypotheses.map((h) => ({
        id: h.id,
        text: h.text,
        source_keys: h.sourceKeys || [],
        viewpoint_summary: h.summary || null,
        viewpoint_details: h.viewpointDetails || null,
        search_keyword: h.searchKeyword || null,
      })),
    }),
  })
  progress(task)
  const deadline = Date.now() + 11 * 60 * 1000
  while (task.status === 'queued' || task.status === 'running') {
    if (Date.now() > deadline)
      throw new ApiError(
        '等待超时，远端任务可能仍在运行。请保留任务 ID 并查询，避免重复采集费用。',
        'POLL_TIMEOUT',
        task.id,
      )
    await new Promise((resolve) => setTimeout(resolve, 1200))
    try {
      task = await request<ApiTask>(`/analysis/${encodeURIComponent(task.id)}`)
    } catch (error) {
      if (error instanceof ApiError) error.taskId = task.id
      throw error
    }
    progress(task)
  }
  if (task.status === 'failed')
    throw new ApiError(
      task.error?.message || '分析失败，未生成替代结果。',
      task.error?.code || 'TASK_FAILED',
      task.id,
    )
  if (!task.result) throw new ApiError('任务没有返回有效分析结果。', 'EMPTY_RESULT', task.id)
  return task
}
export function adaptResults(data: ApiResult): AnalysisResult[] {
  return data.results.map((r) => ({
    hypothesisId: r.hypothesis_id,
    status: (
      {
        LIMITED_SUPPORT: 'supported',
        REFUTED: 'refuted',
        CONFLICT: 'conflict',
        INSUFFICIENT: 'insufficient',
      } as const
    )[r.status],
    mode: 'live',
    analysisKind: r.analysis_kind || 'ai',
    summary: r.ai_summary,
    explanation: r.inference_label,
    inferenceLabel: r.inference_label,
    counts: r.counts,
    decision: r.decision,
    gaps: r.gaps,
    experiment: { questions: r.questions, a: r.copy_a, b: r.copy_b, actions: r.actions },
    evidence: r.evidence.map(({ review: v, judgment: j }, index) => ({
      id: v.evidence_id,
      analysisKind: r.analysis_kind || 'ai',
      original: v.text,
      quote: j.quote,
      translation: j.translation_zh || undefined,
      source:
        v.source === 'amazon_browser_import'
          ? 'Amazon 消费者评论 · 登录浏览器导入'
          : 'Amazon 消费者评论 · Bright Data',
      link: { recordId: v.review_id || undefined, url: v.source_url || undefined },
      date:
        v.published_at ||
        (v.original_date ? `${v.original_date}（日期未标准化）` : '发布日期未提供'),
      language: v.language || '语言未提供',
      level: 'L1',
      sample: `本批次 ${data.collection.usable} 条有效评论；单商品非随机样本`,
      judgment: (
        {
          SUPPORT: 'support',
          OPPOSE: 'oppose',
          NEUTRAL: 'neutral',
          IRRELEVANT: 'irrelevant',
        } as const
      )[j.stance],
      simulated: false,
      marketplace: v.marketplace,
      reviewDomain: v.review_domain,
      rating: v.rating,
      verifiedPurchase: v.verified_purchase,
      helpfulVotes: v.helpful_votes,
      retrievedAt: v.retrieved_at,
      reason: j.reason,
      recordLocator: v.record_locator,
      missingFields: v.missing_fields,
      duplicate: r.decision?.dedup_by_card?.[index]?.is_canonical === false,
    })),
  }))
}
