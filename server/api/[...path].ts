export default defineEventHandler(async (event) => {
  const path = event.path.replace(/^\/api\/?/, '')
  const allowed =
    /^(?:session(?:\/(?:login|logout))?|health|evidence|zhihu\/(?:status|search|resolve|outline)|model\/check|analysis(?:\/(?:import|[a-f0-9-]+))?|amazon\/(?:search|budget|ready-products)|amazon\/products\/[A-Za-z0-9]{10}(?:\/reviews)?)(?:\?.*)?$/
  const shangtanAllowed =
    /^shangtan\/(?:status|example|analyses|reports(?:\/[a-f0-9]{32})?|orders(?:\/[a-f0-9]{32}(?:\/demo-confirm)?)?|refunds)(?:\?.*)?$/
  if (!allowed.test(path) && !shangtanAllowed.test(path))
    throw createError({ statusCode: 404, statusMessage: 'API route not found' })
  const origin = getHeader(event, 'origin')
  const host = getHeader(event, 'host')
  if (!['GET', 'HEAD'].includes(event.method) && origin && new URL(origin).host !== host) {
    throw createError({ statusCode: 403, statusMessage: 'Origin rejected' })
  }
  const config = useRuntimeConfig(event)
  return proxyRequest(event, `${config.apiBase.replace(/\/$/, '')}/api/${path}`, {
    headers: { origin: '' },
  })
})
