import type { ReviewDraft, ReviewImportDraft } from './reviewImport'

/** Parse only a user-supplied, locally saved page. Never fetch a URL or upload HTML. */
export function readAmazonReviewPage(
  html: string,
  asin: string,
  marketplace: 'US' | 'DE',
  maxReviews: number,
): { draft: ReviewImportDraft; found: number } {
  const host = marketplace === 'US' ? 'www.amazon.com' : 'www.amazon.de'
  if (/^[A-Za-z0-9]{10}$/.test(asin)) asin = asin.toUpperCase()
  if (!/^[A-Z0-9]{10}$/.test(asin)) {
    try {
      const product = new URL(asin)
      if (
        product.protocol !== 'https:' ||
        ![host, host.replace('www.', '')].includes(product.hostname) ||
        product.username ||
        product.password ||
        product.port
      )
        throw new Error()
      asin =
        product.pathname
          .match(/\/(?:dp|gp\/product)\/([A-Za-z0-9]{10})(?:\/|$)/)?.[1]
          ?.toUpperCase() || ''
    } catch {
      asin = ''
    }
  }
  if (!/^[A-Z0-9]{10}$/.test(asin)) throw new Error('请先填写 10 位商品 ASIN，再读取页面。')
  if (html.length > 2_000_000) throw new Error('页面超过 2 MB，请改为粘贴所需评论。')
  // The detached document is never inserted into the app. Discard active/resource elements.
  const cleaned = html
    .replace(
      /<(script|style|iframe|object|embed|img|source|video|audio)\b[^>]*>[\s\S]*?<\/\1\s*>/gi,
      '',
    )
    .replace(/<(?:script|iframe|object|embed|img|source|video|audio)\b[^>]*\/?\s*>/gi, '')
    .replace(/<link\b[^>]*>/gi, (tag) => (/\brel\s*=\s*["']canonical["']/i.test(tag) ? tag : ''))
  const doc = new DOMParser().parseFromString(cleaned, 'text/html')
  const productIds = new Set<string>()
  doc.querySelectorAll('input#ASIN, input[name="ASIN"]').forEach((node) => {
    const id = node.getAttribute('value')?.toUpperCase()
    if (id && /^[A-Z0-9]{10}$/.test(id)) productIds.add(id)
  })
  const canonical = doc.querySelector('link[rel="canonical"]')?.getAttribute('href')
  if (canonical) {
    try {
      if (![host, host.replace('www.', '')].includes(new URL(canonical).hostname)) throw new Error()
    } catch {
      throw new Error('页面站点与当前选择不一致，请核对 US / DE。')
    }
  }
  doc.querySelectorAll('a[data-hook="product-link"]').forEach((node) => {
    try {
      const url = new URL(node.getAttribute('href') || '', `https://${host}`)
      if (![host, host.replace('www.', '')].includes(url.hostname)) throw new Error()
      const match = url.pathname.match(/\/(?:dp|gp\/product)\/([A-Z0-9]{10})(?:\/|$)/)
      if (match) productIds.add(match[1]!)
    } catch {
      throw new Error('页面的商品站点与当前选择不一致。')
    }
  })
  if (productIds.size !== 1 || !productIds.has(asin))
    throw new Error('无法确认页面属于所选 ASIN；请检查商品，或改为逐条粘贴并核对来源。')
  const records: ReviewDraft[] = []
  const seen = new Set<string>()
  for (const node of doc.querySelectorAll('[data-hook="review"]')) {
    const id = (node.getAttribute('id') || node.getAttribute('data-review-id') || '').trim()
    const body = node.querySelector('[data-hook="review-body"]')
    body?.querySelectorAll('br').forEach((br) => br.replaceWith(doc.createTextNode('\n')))
    const text = body?.textContent?.trim() || ''
    if (!/^[A-Z0-9]{5,30}$/.test(id) || !text || text.length > 10000 || seen.has(id)) continue
    seen.add(id)
    records.push({
      text,
      sourceUrl: `https://${host}/gp/customer-reviews/${id}`,
      title: '',
      publishedAt: '',
      rating: '',
    })
  }
  if (!records.length)
    throw new Error(
      '页面中没有可读取的评论。请先在 Amazon 登录并看到评论正文，再保存页面；登录页和验证页不能作为评论。',
    )
  const productTitle =
    doc.querySelector('#productTitle, a[data-hook="product-link"]')?.textContent?.trim() || ''
  return {
    draft: {
      productTitle: productTitle.slice(0, 400),
      reviews: records.slice(0, Math.max(1, Math.min(50, maxReviews))),
    },
    found: records.length,
  }
}
