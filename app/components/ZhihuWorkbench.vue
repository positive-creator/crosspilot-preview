<script setup lang="ts">
import { ArrowRight, Search, ExternalLink, LoaderCircle } from 'lucide-vue-next'
import {
  fetchZhihuStatus,
  searchZhihuLive,
  searchZhihuSnapshot,
  setLiveAccessCode,
} from '~/services/api'
import { checkedContext, safeZhihuUrl, sourceLabels } from '~/services/zhihu'
import type { ZhihuContext, ZhihuStatus } from '~/types/zhihu'
const props = defineProps<{ embedded?: boolean; initialQuery?: string }>()
const emit = defineEmits<{ choose: [source: ZhihuContext]; query: [value: string] }>()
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
    emit('choose', item)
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
    const context = checkedContext({
      title: title.value.trim(),
      excerpt: quote.value.trim(),
      source_url: safeZhihuUrl(url.value),
      origin: 'manual',
      retrieved_at: new Date().toISOString(),
    })
    if (!context) throw new Error('来源内容不完整，请检查标题、摘录和链接。')
    choose(context)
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
    } else if (query.value.trim()) await search()
  } catch {
    if (query.value.trim()) await search()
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
          :disabled="busy"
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
        :key="item.source_url"
        class="zhihu-record"
        :class="{ chosen: selected?.source_url === item.source_url }"
      >
        <div class="zhihu-record-meta">
          <span>{{ sourceLabels[item.origin] }}</span><span>{{ item.author || '作者未记录' }}</span>
        </div>
        <h3>
          {{ item.title }}<span v-if="item.origin === 'snapshot'"> · {{ index + 1 }}</span>
        </h3>
        <blockquote>{{ item.excerpt }}</blockquote>
        <div class="zhihu-record-actions">
          <a :href="item.source_url" target="_blank" rel="noopener noreferrer"
            >回知乎核对原文 <ExternalLink :size="13" /></a
          ><button class="button secondary small" @click="choose(item)">
            {{ selected?.source_url === item.source_url ? '已选择这条来源' : '选择这个观点' }}
          </button>
        </div>
      </article>
      <p v-if="searched && !busy && !items.length" class="zhihu-note">
        没有可用摘录，可以换个关键词，或手动添加一条知乎来源。
      </p>
    </div>
    <details class="zhihu-manual">
      <summary>我已经有知乎链接，手动添加来源</summary>
      <form @submit.prevent="manual">
        <p class="zhihu-note">
          手动摘录不会自动抓取链接，请保留原意，并回原文核对。仅保存不超过 300 字的摘录。
        </p>
        <label for="zhihu-title"
          >原文标题<input id="zhihu-title" v-model="title" maxlength="200" required
        /></label>
        <label for="zhihu-url"
          >知乎内容链接<input
            id="zhihu-url"
            v-model="url"
            type="url"
            maxlength="1000"
            placeholder="https://www.zhihu.com/question/…"
            required
        /></label>
        <label for="zhihu-quote"
          >原文摘录<textarea id="zhihu-quote" v-model="quote" rows="4" maxlength="300" required />
        </label>
        <button class="button secondary">选择这条手动来源</button>
      </form>
    </details>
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
