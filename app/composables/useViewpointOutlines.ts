import type { ViewpointOutline } from '~/services/api'
import type { ZhihuContext } from '~/types/zhihu'
import { sourceKey } from '~/services/zhihu'

export function useViewpointOutlines() {
  const entries = useState<Record<string, { signature: string; outline: ViewpointOutline }>>(
    'viewpoint-outlines-v1',
    () => ({}),
  )
  function get(context: ZhihuContext) {
    const entry = entries.value[sourceKey(context)]
    return entry?.signature === JSON.stringify(context) ? entry.outline : undefined
  }
  function put(context: ZhihuContext, outline: ViewpointOutline) {
    if (outline.key !== sourceKey(context)) return
    entries.value[outline.key] = { signature: JSON.stringify(context), outline }
  }
  return { get, put }
}
