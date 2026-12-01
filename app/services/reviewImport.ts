import type { ReviewImportPayload } from '../types/api'

export interface ReviewDraft {
  text: string
  sourceUrl: string
  title: string
  publishedAt: string
  rating: string
}
export interface ReviewImportDraft {
  productTitle: string
  reviews: ReviewDraft[]
}
export interface ImportIssue {
  field: string
  message: string
}
export const emptyReview = (): ReviewDraft => ({
  text: '',
  sourceUrl: '',
  title: '',
  publishedAt: '',
  rating: '',
})
export const emptyReviewImport = (): ReviewImportDraft => ({
  productTitle: '',
  reviews: [emptyReview()],
})

export function prepareReviewImport(
  draft: ReviewImportDraft,
  asinOrUrl: string,
  marketplace: 'US' | 'DE',
  maxReviews: number,
): { payload: ReviewImportPayload | null; issues: ImportIssue[] } {
  const issues: ImportIssue[] = []
  const host = marketplace === 'US' ? 'www.amazon.com' : 'www.amazon.de'
  let asin = asinOrUrl.trim().toUpperCase()
  if (!/^[A-Z0-9]{10}$/.test(asin)) {
    try {
      const url = new URL(asinOrUrl.trim())
      const match = url.pathname.match(/\/(?:dp|gp\/product)\/([A-Za-z0-9]{10})(?:\/|$)/)
      if (
        url.protocol !== 'https:' ||
        ![host, host.replace('www.', '')].includes(url.hostname) ||
        url.username ||
        url.password ||
        (url.port && url.port !== '443') ||
        !match
      )
        throw new Error()
      asin = match[1]!.toUpperCase()
    } catch {
      issues.push({ field: 'asin', message: '请先填写所选 Amazon 站点的商品链接或 10 位 ASIN。' })
    }
  }
  if (!draft.productTitle.trim() || draft.productTitle.length > 400)
    issues.push({ field: 'productTitle', message: '请填写商品名称（最多 400 字）。' })
  const cap = Math.max(1, Math.min(50, maxReviews))
  if (!draft.reviews.length || draft.reviews.length > cap)
    issues.push({ field: 'reviews', message: `本次可导入 1–${cap} 条评论，请调整数量。` })
  const ids = new Set<string>()
  const reviews: ReviewImportPayload['reviews'] = []
  draft.reviews.forEach((review, i) => {
    const prefix = `reviews.${i}`
    const label = `评论 ${i + 1}`
    if (!review.text.trim() || review.text.length > 10000)
      issues.push({
        field: `${prefix}.text`,
        message: `${label}：请粘贴评论原文（最多 10,000 字）。`,
      })
    let id = '',
      sourceUrl = ''
    try {
      const url = new URL(review.sourceUrl.trim())
      const match = url.pathname.match(
        /^\/(?:gp\/customer-reviews|portal\/customer-reviews\/srp\/-|review)\/([A-Z0-9]{5,30})(?:\/|$)/,
      )
      if (
        url.protocol !== 'https:' ||
        ![host, host.replace('www.', '')].includes(url.hostname) ||
        url.username ||
        url.password ||
        (url.port && url.port !== '443') ||
        !match ||
        [...url.searchParams.keys()].some((key) =>
          /token|csrf|openid|session|cookie|password|email|authorization/i.test(key),
        )
      )
        throw new Error()
      id = match[1]!
      sourceUrl = `https://${host}/gp/customer-reviews/${id}`
      if (ids.has(id))
        issues.push({
          field: `${prefix}.sourceUrl`,
          message: `${label}与前面的评论重复，请删除重复项。`,
        })
      ids.add(id)
    } catch {
      issues.push({
        field: `${prefix}.sourceUrl`,
        message: `${label}：请填写所选站点的评论永久链接，不能使用商品页或登录链接。`,
      })
    }
    if (review.title.length > 400)
      issues.push({ field: `${prefix}.title`, message: `${label}标题最多 400 字。` })
    if (
      review.publishedAt &&
      (!/^\d{4}-\d{2}-\d{2}$/.test(review.publishedAt) ||
        Number.isNaN(Date.parse(review.publishedAt)) ||
        new Date(review.publishedAt).toISOString().slice(0, 10) !== review.publishedAt)
    )
      issues.push({ field: `${prefix}.publishedAt`, message: `${label}：请填写有效发布日期。` })
    const rating = review.rating ? Number(review.rating) : null
    if (rating !== null && (!Number.isFinite(rating) || rating < 1 || rating > 5))
      issues.push({
        field: `${prefix}.rating`,
        message: `${label}：星级须为 1–5，未提供时请留空。`,
      })
    reviews.push({
      asin,
      review_id: id,
      text: review.text.trim(),
      source_url: sourceUrl,
      title: review.title.trim() || null,
      published_at: review.publishedAt || null,
      rating,
    })
  })
  return {
    payload: issues.length ? null : { product_title: draft.productTitle.trim(), reviews },
    issues,
  }
}
