import type { Product, Hypothesis } from '../types'
import type { ZhihuContext } from '../types/zhihu'
import type { ReviewImportDraft } from './reviewImport'
import { checkedContext } from './zhihu'

export interface ResearchDraft {
  id: string
  title: string
  step: number
  query: string
  contexts?: ZhihuContext[]
  context: ZhihuContext | null
  product: Product
  hypotheses: Hypothesis[]
  asin: string
  marketplace: 'US' | 'DE'
  sourceMode: 'import' | 'collect'
  reviews: ReviewImportDraft
  taskId: string
  updatedAt: string
}
const KEY = 'crosspilot.research-drafts.v1'
const record = (v: any) => v && typeof v === 'object' && !Array.isArray(v)
function valid(v: any): v is ResearchDraft {
  return (
    record(v) &&
    typeof v.id === 'string' &&
    typeof v.title === 'string' &&
    Number.isInteger(v.step) &&
    v.step >= 1 &&
    v.step <= 4 &&
    typeof v.query === 'string' &&
    (v.context === null || !!checkedContext(v.context)) &&
    (v.contexts === undefined ||
      (Array.isArray(v.contexts) &&
        v.contexts.length <= 5 &&
        v.contexts.every((c: unknown) => !!checkedContext(c)))) &&
    record(v.product) &&
    ['name', 'description', 'market', 'category', 'channel'].every(
      (k) => typeof v.product[k] === 'string',
    ) &&
    Array.isArray(v.hypotheses) &&
    v.hypotheses.length >= 1 &&
    v.hypotheses.length <= 5 &&
    v.hypotheses.every(
      (h: any) => record(h) && typeof h.id === 'string' && typeof h.text === 'string',
    ) &&
    typeof v.asin === 'string' &&
    ['US', 'DE'].includes(v.marketplace) &&
    ['import', 'collect'].includes(v.sourceMode) &&
    record(v.reviews) &&
    typeof v.reviews.productTitle === 'string' &&
    Array.isArray(v.reviews.reviews) &&
    v.reviews.reviews.length <= 50 &&
    v.reviews.reviews.every(
      (r: any) =>
        record(r) &&
        ['text', 'sourceUrl', 'title', 'publishedAt', 'rating'].every(
          (k) => typeof r[k] === 'string',
        ),
    ) &&
    typeof v.taskId === 'string' &&
    Number.isFinite(Date.parse(v.updatedAt))
  )
}
function read(): { active: string; drafts: ResearchDraft[] } {
  const raw = localStorage.getItem(KEY)
  if (!raw) return { active: '', drafts: [] }
  const value = JSON.parse(raw)
  if (
    !record(value) ||
    value.version !== 1 ||
    !Array.isArray(value.drafts) ||
    !value.drafts.every(valid) ||
    typeof value.active !== 'string'
  )
    throw new Error('研究草稿无法读取，请保留当前资料后重试。')
  return value
}
export function listResearchDrafts() {
  return read().drafts
}
export function readResearchDraft(id?: string) {
  const data = read()
  const draft = data.drafts.find((d) => d.id === (id || data.active))
  return draft ? { ...draft, context: checkedContext(draft.context) } : null
}
export function saveResearchDraft(draft: ResearchDraft) {
  if (!valid(draft)) throw new Error('草稿内容不完整，暂未保存。')
  const data = read()
  localStorage.setItem(
    KEY,
    JSON.stringify({
      version: 1,
      active: draft.id,
      drafts: [draft, ...data.drafts.filter((d) => d.id !== draft.id)].slice(0, 50),
    }),
  )
}
