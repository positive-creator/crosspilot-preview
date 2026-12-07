import { createReadStream, existsSync, statSync } from 'node:fs'
import { resolve } from 'node:path'

// A fixed public film, never a caller-supplied filesystem path. Nitro's default
// static handler ignores Range, so serve bounded reads for native video seeking.
export default defineEventHandler((event) => {
  if (!['GET', 'HEAD'].includes(event.method)) {
    setResponseHeader(event, 'Allow', 'GET, HEAD')
    throw createError({ statusCode: 405, statusMessage: 'Method not allowed' })
  }
  const built = resolve('.output/public/media/kanshan-product-demo.mp4')
  const file = existsSync(built) ? built : resolve('public/media/kanshan-product-demo.mp4')
  if (!existsSync(file)) throw createError({ statusCode: 404, statusMessage: 'Film unavailable' })
  const size = statSync(file).size
  setResponseHeaders(event, {
    'Content-Type': 'video/mp4',
    'Accept-Ranges': 'bytes',
    'Cache-Control': 'public, max-age=3600',
    'X-Content-Type-Options': 'nosniff',
  })
  let start = 0
  let end = size - 1
  const range = getHeader(event, 'range')
  if (range && event.method !== 'HEAD') {
    const match = /^bytes=(\d*)-(\d*)$/.exec(range)
    if (match && (match[1] || match[2])) {
      if (!match[1]) start = Math.max(0, size - Number(match[2]))
      else {
        start = Number(match[1])
        if (match[2]) end = Math.min(Number(match[2]), size - 1)
      }
    }
    if (
      !match ||
      !(match[1] || match[2]) ||
      !Number.isSafeInteger(start) ||
      !Number.isSafeInteger(end) ||
      start > end ||
      start >= size ||
      (!match[1] && Number(match[2]) === 0)
    ) {
      setResponseStatus(event, 416)
      setResponseHeader(event, 'Content-Range', `bytes */${size}`)
      event.node.res.end()
      return
    }
    setResponseStatus(event, 206)
    setResponseHeader(event, 'Content-Range', `bytes ${start}-${end}/${size}`)
  }
  setResponseHeader(event, 'Content-Length', end - start + 1)
  if (event.method === 'HEAD') {
    event.node.res.end()
    return
  }
  return sendStream(event, createReadStream(file, { start, end }))
})
