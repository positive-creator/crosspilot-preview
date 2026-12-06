import type { ZhihuContext } from '../types/zhihu'
import type { Hypothesis, AnalysisResult } from '../types'

export const sourceLabels = {
  live: '知乎 API 摘要',
  snapshot: '历史摘录 · 待复核',
  manual: '手动摘录 · 待复核',
}

export function safeZhihuUrl(value: string): string {
  const url = new URL(value.trim())
  const main = ['zhihu.com', 'www.zhihu.com'].includes(url.hostname)
  if (
    url.protocol !== 'https:' ||
    url.username ||
    url.password ||
    url.port ||
    !(main
      ? /^\/(?:question\/\d+(?:\/answer\/\d+)?|answer\/\d+|pin\/\d+)\/?$/.test(url.pathname)
      : url.hostname === 'zhuanlan.zhihu.com' && /^\/p\/\d+\/?$/.test(url.pathname))
  )
    throw new Error('请填写 https 开头的知乎问题、回答、文章或想法链接。')
  for (const key of [...url.searchParams.keys()]) {
    if (!['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'].includes(key))
      url.searchParams.delete(key)
  }
  url.hash = ''
  return url.toString()
}
export function checkedContext(value: unknown): ZhihuContext | null {
  if (!value || typeof value !== 'object') return null
  const v = value as ZhihuContext
  if (
    typeof v.title !== 'string' ||
    !v.title.trim() ||
    v.title.length > 200 ||
    typeof v.excerpt !== 'string' ||
    !v.excerpt.trim() ||
    v.excerpt.length > 300 ||
    !['live', 'snapshot', 'manual'].includes(v.origin)
  )
    return null
  try {
    return { ...v, source_url: safeZhihuUrl(v.source_url) }
  } catch {
    return null
  }
}
export function discussionDraft(
  context: ZhihuContext | null,
  hypotheses: Hypothesis[],
  results: AnalysisResult[],
  product: string,
): string {
  const labels = {
    supported: '有限支持',
    refuted: '反对证据',
    conflict: '存在分歧',
    insufficient: '证据不足',
  }
  const evidence = [
    ...new Map(
      results
        .flatMap((r) => r.evidence)
        .filter((e) => !e.simulated)
        .map((e) => [e.id, e]),
    ).values(),
  ]
  const links = [...new Set(evidence.map((e) => e.link.url).filter(Boolean))]
  return [
    ...(context
      ? [
          `关于「${context.title}」，我做了一次小样本对照`,
          `讨论来源：${context.source_url}`,
          `作者：${context.author || '未记录，请回原文确认'}；来源类型：${sourceLabels[context.origin]}`,
          `原文摘录：${context.excerpt}`,
        ]
      : [
          `我想验证：${hypotheses[0]?.text || '一个出海问题'}`,
          '观点来源：自行提出，未关联知乎原文。',
        ]),
    '',
    `对照商品：${product}`,
    ...results.map(
      (r) =>
        `- ${hypotheses.find((h) => h.id === r.hypothesisId)?.text || '待验证观点'}：${labels[r.status]}。${r.summary}`,
    ),
    '',
    `样本边界：本批次 ${evidence.length} 条不同的真实评论，仅为单商品非随机样本，不能代表市场整体偏好。知乎观点未计入消费者支持率。`,
    ...links.map((url) => `评论来源：${url}`),
    '',
    '想请教大家：',
    ...[...new Set(results.flatMap((r) => r.experiment.questions))]
      .slice(0, 3)
      .map((q) => `- ${q}`),
    '',
    '这是一份待核对的讨论草稿，请先检查原文、商品和结论，再自行发布。',
  ].join('\n')
}
