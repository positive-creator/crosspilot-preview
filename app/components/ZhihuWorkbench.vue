<script setup lang="ts">
import { ArrowRight, Search, ExternalLink, LoaderCircle } from 'lucide-vue-next'
import {
  resolveZhihuLink,
  fetchZhihuStatus,
  searchZhihuLive,
  searchZhihuSnapshot,
  setLiveAccessCode,
} from '~/services/api'
import {
  checkedContext,
  checkedSources,
  sourceKey,
  safeZhihuUrl,
  sourceLabels,
} from '~/services/zhihu'
import type { ZhihuContext, ZhihuStatus } from '~/types/zhihu'
const props = defineProps<{
  embedded?: boolean
  initialQuery?: string
  initialSources?: ZhihuContext[]
  preparing?: boolean
}>()
const emit = defineEmits<{
  choose: [sources: ZhihuContext[]]
  selection: [sources: ZhihuContext[]]
  query: [value: string]
}>()
const chosen = ref<ZhihuContext[]>(checkedSources(props.initialSources))
watch(
  () => props.initialSources,
  (value) => {
    chosen.value = checkedSources(value)
  },
  { deep: true },
)
function isChosen(item: ZhihuContext) {
  return chosen.value.some((v) => sourceKey(v) === sourceKey(item))
}
function toggle(item: ZhihuContext) {
  if (props.preparing) return
  error.value = ''
  if (isChosen(item)) chosen.value = chosen.value.filter((v) => sourceKey(v) !== sourceKey(item))
  else if (chosen.value.length < 5) chosen.value = [...chosen.value, item]
  else {
    error.value = '一次最多选择 5 条观点，可先取消一条。'
    return
  }
  emit('selection', chosen.value)
}
function continueSelection() {
  if (chosen.value.length) emit('choose', chosen.value)
}
const query = ref(props.initialQuery || '')
watch(query, (value) => {
  emit('query', value)
  items.value = []
  selected.value = null
  searched.value = false
  notice.value = ''
})
watch(
  () => props.initialQuery,
  (value) => {
    if (value !== undefined) query.value = value
  },
)
const auth = useBrowserAuth()
const searchMode = ref<'snapshot' | 'live'>('snapshot')
const status = ref<ZhihuStatus | null>(null)
const items = ref<ZhihuContext[]>([])
const selected = ref<ZhihuContext | null>(null)
const claim = ref('')
const busy = ref(false)
const initializing = ref(true)
const error = ref('')
const notice = ref('')
const searched = ref(false)
const title = ref('')
const url = ref('')
const quote = ref('')
const identified = ref<ZhihuContext | null>(null)
const resolving = ref(false)
const manualNotice = ref('')
let resolveVersion = 0
watch(url, () => {
  if (identified.value) {
    if (title.value === identified.value.title) title.value = ''
    if (quote.value === identified.value.excerpt) quote.value = ''
    identified.value = null
  }
  resolveVersion++
  manualNotice.value = ''
})
async function identifyLink() {
  const version = ++resolveVersion
  resolving.value = true
  error.value = ''
  manualNotice.value = ''
  try {
    const canonical = safeZhihuUrl(url.value).split('?')[0]!
    const existing = [...items.value, ...chosen.value].find(
      (v) => safeZhihuUrl(v.source_url).split('?')[0] === canonical,
    )
    const response = existing
      ? { item: existing, notice: '已匹配对应来源，请核对后添加。' }
      : await resolveZhihuLink(canonical)
    if (version !== resolveVersion) return
    const item = checkedContext(response.item)
    if (!item) throw new Error('未取得有效摘录，请手动补充。')
    identified.value = item
    title.value = item.title
    quote.value = item.excerpt
    manualNotice.value = response.notice
  } catch (e) {
    if (version === resolveVersion)
      error.value = e instanceof Error ? e.message : '链接识别失败，请手动补充。'
  } finally {
    resolving.value = false
  }
}

const pending = useState<{ context: ZhihuContext; claim: string } | null>(
  'pending-zhihu-context',
  () => null,
)
watch(searchMode, () => {
  searched.value = false
  items.value = []
  selected.value = null
  notice.value = ''
  error.value = ''
})
async function search() {
  if (busy.value) return
  if (!query.value.trim()) {
    error.value = '先写一个商品或讨论关键词。'
    return
  }
  error.value = ''
  selected.value = null
  items.value = []
  notice.value = ''
  busy.value = true
  searched.value = false
  try {
    const response = await (searchMode.value === 'live'
      ? searchZhihuLive(query.value.trim())
      : searchZhihuSnapshot(query.value.trim()))
    items.value = response.items.map(checkedContext).filter((v): v is ZhihuContext => !!v)
    notice.value =
      response.notice +
      (response.mode === 'live' && response.cached ? ' 本次读取 12 小时内的缓存。' : '')
    searched.value = true
  } catch (e) {
    error.value = e instanceof Error ? e.message : '检索失败，请改用手动来源。'
  } finally {
    busy.value = false
  }
}
async function choose(item: ZhihuContext) {
  selected.value = item
  if (props.embedded) {
    if (!isChosen(item)) toggle(item)
    return
  }
  claim.value = ''
  error.value = ''
  await nextTick()
  document.getElementById('zhihu-claim')?.focus({ preventScroll: true })
  document.querySelector('.zhihu-selection')?.scrollIntoView({
    block: 'start',
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
  })
}
function manual() {
  try {
    if (!title.value.trim() || !quote.value.trim())
      throw new Error('请填写标题和不超过 300 字的原文摘录。')
    const attribution =
      identified.value &&
      identified.value.source_url.split('?')[0] === safeZhihuUrl(url.value).split('?')[0]
        ? identified.value
        : null
    const context = checkedContext({
      title: title.value.trim(),
      excerpt: quote.value.trim(),
      source_url: safeZhihuUrl(url.value),
      origin:
        attribution &&
        attribution.excerpt === quote.value.trim() &&
        attribution.title === title.value.trim()
          ? attribution.origin
          : 'manual',
      author: attribution?.author || null,
      retrieved_at: new Date().toISOString(),
    })
    if (!context) throw new Error('来源内容不完整，请检查标题、摘录和链接。')
    if (!isChosen(context)) toggle(context)
    manualNotice.value = '已加入观点清单，可继续添加。'
  } catch (e) {
    error.value = e instanceof Error ? e.message : '请检查来源信息。'
  }
}
async function continueToWorkspace() {
  if (!selected.value || !claim.value.trim()) {
    error.value = '请把原文整理成一句你想验证的卖点。'
    return
  }
  pending.value = { context: { ...selected.value }, claim: claim.value.trim() }
  await navigateTo('/workspace?from=zhihu')
}
onMounted(async () => {
  try {
    status.value = await fetchZhihuStatus()
    if (status.value.enabled) {
      searchMode.value = 'live'
      await nextTick()
      notice.value =
        '知乎实时检索已接入。登录后点击“检索知乎”获取来源；项目所有者也可使用访问码。打开页面不会自动调用接口。'
    }
  } catch {
    error.value = '暂时无法检查实时接口状态。当前仅展示历史摘录，可稍后刷新，或手动填写知乎来源。'
  } finally {
    initializing.value = false
  }
})
</script>
<template>
  <section class="zhihu-source">
    <h2 v-if="!embedded">找一个值得验证的观点</h2>
    <div class="zhihu-modes" role="group" aria-label="知乎资料来源">
      <button
        :class="{ active: searchMode === 'snapshot' }"
        :disabled="busy || initializing"
        @click="searchMode = 'snapshot'"
      >
        历史摘录
      </button>
      <button
        :class="{ active: searchMode === 'live' }"
        :disabled="busy || initializing"
        @click="searchMode = 'live'"
      >
        知乎实时检索
      </button>
    </div>
    <form class="zhihu-search" @submit.prevent="search">
      <label for="zhihu-query">商品或讨论关键词</label>
      <div>
        <input
          id="zhihu-query"
          v-model="query"
          maxlength="120"
          :disabled="busy || initializing"
          placeholder="例如：旅行收纳包"
        /><button
          class="button primary"
          :disabled="busy || initializing || (searchMode === 'live' && !status?.enabled)"
        >
          <LoaderCircle v-if="busy" class="spin" :size="16" /><Search v-else :size="16" />{{
            busy ? '查找中' : searchMode === 'live' ? '检索知乎' : '查找摘录'
          }}
        </button>
      </div>
      <template v-if="searchMode === 'live'">
        <p class="zhihu-note">
          {{
            status?.enabled
              ? auth.session.value.authenticated
                ? `每日最多 ${status.daily_limit} 次新检索 · 同词优先缓存`
                : `登录后可直接检索，或使用所有者访问码；本服务每日最多 ${status.daily_limit} 次新检索。`
              : '实时检索尚未启用。服务端需配置知乎 Access Secret；可以先使用历史摘录或下方手动来源。'
          }}
        </p>
        <p v-if="status?.enabled && !auth.session.value.authenticated" class="trial-access-note">
          <NuxtLink to="/login?next=/zhihu">使用测试账号登录</NuxtLink>，无需寻找访问码。
        </p>
        <label v-if="status?.enabled && !auth.session.value.authenticated" for="zhihu-access"
          >网站所有者访问码<input
            id="zhihu-access"
            type="password"
            autocomplete="off"
            placeholder="仅在当前页面内存中使用"
            @input="setLiveAccessCode(($event.target as HTMLInputElement).value)"
        /></label>
      </template>
    </form>
    <details v-if="notice" class="flow-source-note">
      <summary>来源说明</summary>
      <p class="zhihu-notice" role="status">{{ notice }}</p>
    </details>
    <div class="zhihu-results" :aria-busy="busy">
      <article
        v-for="(item, index) in items"
        :key="sourceKey(item)"
        class="zhihu-record"
        :class="{ chosen: isChosen(item) }"
      >
        <div class="zhihu-record-meta">
          <span>{{ sourceLabels[item.origin] }}</span><span>{{ item.author || '作者未记录' }}</span>
        </div>
        <h3>
          {{ item.title }}<span v-if="item.origin === 'snapshot'"> · {{ index + 1 }}</span>
        </h3>
        <blockquote class="viewpoint-preview">{{ item.excerpt }}</blockquote>
        <details class="viewpoint-full-excerpt">
          <summary>阅读完整摘录</summary>
          <blockquote>{{ item.excerpt }}</blockquote>
        </details>
        <div class="zhihu-record-actions">
          <a :href="item.source_url" target="_blank" rel="noopener noreferrer"
            >回知乎核对原文 <ExternalLink :size="13"
          /></a>
          <label class="viewpoint-check">
            <input
              type="checkbox"
              :checked="isChosen(item)"
              :disabled="preparing || (chosen.length >= 5 && !isChosen(item))"
              :aria-label="`已阅读，选择观点：${item.title}`"
              @change="toggle(item)"
            />
            {{ isChosen(item) ? '已加入研究' : '已阅读，选入研究' }}
          </label>
        </div>
      </article>
      <p v-if="searched && !busy && !items.length" class="zhihu-note">
        没有可用摘录，可以换个关键词，或手动添加一条知乎来源。
      </p>
    </div>
    <details class="zhihu-manual">
      <summary>我已经有知乎链接，手动添加来源</summary>
      <form @submit.prevent="manual">
        <p class="zhihu-note">粘贴链接，识别后核对摘录。未命中缓存时占用 1 次知乎检索。</p>
        <label for="zhihu-url"
          >知乎内容链接<input
            id="zhihu-url"
            v-model="url"
            type="url"
            maxlength="1000"
            placeholder="https://www.zhihu.com/question/…"
            required
        /></label>
        <button
          type="button"
          class="button secondary small"
          :disabled="resolving || !url.trim()"
          @click="identifyLink"
        >
          <LoaderCircle v-if="resolving" class="spin" :size="16" />{{
            resolving ? '识别中' : '识别链接并填充'
          }}
        </button>
        <p v-if="manualNotice" role="status" class="zhihu-note">{{ manualNotice }}</p>
        <label for="zhihu-title"
          >原文标题<input id="zhihu-title" v-model="title" maxlength="200" required
        /></label>
        <label for="zhihu-quote"
          >原文摘录<textarea id="zhihu-quote" v-model="quote" rows="4" maxlength="300" required />
        </label>
        <button class="button secondary">加入观点清单</button>
      </form>
    </details>
    <div v-if="embedded && chosen.length" class="viewpoint-basket">
      <div>
        <strong>已选 {{ chosen.length }} 条观点</strong><span>AI 整理后确认问题 · 缓存优先</span>
      </div>
      <ul>
        <li v-for="(item, index) in chosen" :key="sourceKey(item)">
          <span>{{ index + 1 }}. {{ item.title }}</span>
          <button class="text-button" :aria-label="`移除观点：${item.title}`" @click="toggle(item)">
            移除
          </button>
        </li>
      </ul>
      <button class="button primary" :disabled="preparing" @click="continueSelection">
        {{ preparing ? '正在整理观点…' : '带入确认问题' }} <ArrowRight :size="16" />
      </button>
    </div>
    <div v-if="selected && !embedded" class="zhihu-selection">
      <h2>把观点变成一个可以验证的问题</h2>
      <p>已选：{{ selected.title }} · {{ sourceLabels[selected.origin] }}</p>
      <label for="zhihu-claim"
        >你想验证的卖点假设<input
          id="zhihu-claim"
          v-model="claim"
          maxlength="200"
          placeholder="例如：短途旅行时，收纳包的隔层越多越好"
      /></label>
      <p class="zhihu-note">
        请自行概括，这里没有自动提炼或判断。下一步核对商品，再导入真实评论。知乎观点不计入消费者支持率。
      </p>
      <button class="button primary" @click="continueToWorkspace">
        带入完整工作台 <ArrowRight :size="16" />
      </button>
    </div>
    <p v-if="error" class="zhihu-error" role="alert">{{ error }}</p>
  </section>
</template>
