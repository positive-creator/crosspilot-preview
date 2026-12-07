<script setup lang="ts">
import {
  ArrowRight,
  ArrowUpRight,
  FileUp,
  FileText,
  LoaderCircle,
  LockKeyhole,
  ChevronDown,
  Quote,
  Download,
  RotateCcw,
  Trash2,
  Search,
  ShieldCheck,
  Plus,
} from 'lucide-vue-next'
type Evidence = { id: string; text: string; rating: number | null }
type Topic = {
  id: string
  title: string
  count: number
  percent: number
  evidence: Evidence[]
  opportunity: string
  validation: string
  caution: string
  ai_enhanced?: boolean
}
type Report = {
  id: string
  product: string
  source: string
  collected_at: string
  created_at: string
  synthetic: boolean
  mode: string
  notice: string
  version: string
  valid_count: number
  rejected: { line: number; reason: string }[]
  sample_sufficient: boolean
  topics: Topic[]
  topic_count: number
  unlocked: boolean
  plan: string[] | null
  limitation: string
}
type HistoryItem = Pick<
  Report,
  'id' | 'product' | 'created_at' | 'synthetic' | 'mode' | 'valid_count' | 'unlocked'
>
type Order = { id: string; status: string; amount: number; payment_mode: string }
const route = useRoute()
const historyPage = computed(() => route.path === '/reports')
const historicalReport = computed(() => typeof route.query.report === 'string')
const status = ref<{ model_configured: boolean; model?: string } | null>(null)
const ready = ref(false),
  error = ref(''),
  note = ref('')
const sourceTab = ref<'sample' | 'upload'>('sample')
const product = ref(''),
  source = ref(''),
  collectedAt = ref(''),
  csv = ref(''),
  fileName = ref('')
const synthetic = ref(false),
  authorized = ref(false),
  useLlm = ref(false),
  busy = ref(false),
  busyStage = ref('')
const report = ref<Report | null>(null),
  history = ref<HistoryItem[]>([]),
  order = ref<Order | null>(null)
const checkout = ref(false),
  checkoutAccepted = ref(false),
  orderBusy = ref(false)
const expanded = ref<Record<string, boolean>>({}),
  deleteId = ref('')
const canRun = computed(
  () => ready.value && csv.value && product.value.trim() && authorized.value && !busy.value,
)
const step = computed(() => (!report.value ? 1 : report.value.unlocked ? 3 : 2))
const date = (s: string) =>
  new Date(s).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false })
watch(error, async (message) => {
  if (!message) return
  await nextTick()
  const alert = document.getElementById('st-error')
  alert?.focus({ preventScroll: true })
  alert?.scrollIntoView({ block: 'center', behavior: 'instant' })
})
async function api<T>(path: string, options: Record<string, unknown> = {}): Promise<T> {
  try {
    return (await $fetch<T>(`/api/shangtan${path}`, options)) as T
  } catch (e: any) {
    throw new Error(
      e?.data?.detail ||
        e?.data?.error?.message ||
        '服务暂时无法连接，请稍后重试。免费实例首次唤醒可能需要约一分钟。',
    )
  }
}
async function loadExample() {
  error.value = ''
  note.value = ''
  try {
    const v = await api<{ product: string; source: string; csv_text: string }>('/example')
    product.value = v.product
    source.value = v.source
    csv.value = v.csv_text
    fileName.value = 'pet-fountain-synthetic.csv'
    synthetic.value = true
    authorized.value = true
    collectedAt.value = ''
    sourceTab.value = 'sample'
  } catch (e) {
    error.value = (e as Error).message
  }
}
function switchTab(tab: 'sample' | 'upload') {
  sourceTab.value = tab
  error.value = ''
  note.value = ''
  csv.value = ''
  fileName.value = ''
  product.value = ''
  source.value = ''
  authorized.value = false
  synthetic.value = false
  if (tab === 'sample') void loadExample()
}
async function upload(event: Event) {
  error.value = ''
  note.value = ''
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  if (file.size > 5 * 1024 * 1024) {
    error.value = '文件超过 5MB，请缩小文件后重试。'
    return
  }
  csv.value = await file.text()
  fileName.value = file.name
  synthetic.value = false
  authorized.value = false
}
function saveFile(text: string, name: string, type = 'text/markdown;charset=utf-8') {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
function template() {
  saveFile(
    '\ufeffreview_id,text,rating\nR001,"填写有权分析的评论原文",3\n',
    '商探AI_评论模板.csv',
    'text/csv;charset=utf-8',
  )
}
async function analyze() {
  if (!canRun.value) return
  error.value = ''
  note.value = ''
  busy.value = true
  busyStage.value = '校验评论，整理可追溯的证据…'
  const timer = setTimeout(() => {
    busyStage.value = useLlm.value
      ? '正在生成 AI 建议并核对引用，请保留此页面…'
      : '正在归类主题并计算样本内占比…'
  }, 800)
  try {
    report.value = await api<Report>('/analyses', {
      method: 'POST',
      body: {
        product: product.value,
        source: source.value || '用户授权导入（未提供详细来源）',
        collected_at: collectedAt.value || '未提供',
        csv_text: csv.value,
        authorized: authorized.value,
        use_llm: useLlm.value,
        synthetic: synthetic.value,
      },
    })
    order.value = null
    checkout.value = false
    expanded.value = {}
    checkoutAccepted.value = false
    if (report.value.topics[0]) expanded.value[report.value.topics[0].id] = true
    await nextTick()
    document.getElementById('st-report')?.focus({ preventScroll: true })
    if (window.innerWidth < 900)
      document.getElementById('st-report')?.scrollIntoView({ block: 'start', behavior: 'smooth' })
    history.value = await api<HistoryItem[]>('/reports')
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    clearTimeout(timer)
    busy.value = false
  }
}
async function openReport(id: string) {
  error.value = ''
  note.value = ''
  try {
    report.value = await api<Report>(`/reports/${id}`)
    if (report.value.topics[0]) expanded.value[report.value.topics[0].id] = true
  } catch (e) {
    error.value = (e as Error).message
  }
}
async function beginCheckout() {
  if (!report.value || orderBusy.value) return
  orderBusy.value = true
  error.value = ''
  try {
    order.value = await api<Order>('/orders', {
      method: 'POST',
      body: { report_id: report.value.id },
    })
    if (order.value.status === 'DEMO_PAID')
      report.value = await api<Report>(`/reports/${report.value.id}`)
    else checkout.value = true
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    orderBusy.value = false
  }
}
async function confirmDemo() {
  if (!order.value || !report.value || !checkoutAccepted.value || orderBusy.value) return
  orderBusy.value = true
  error.value = ''
  try {
    await api(`/orders/${order.value.id}/demo-confirm`, { method: 'POST' })
    order.value = await api<Order>(`/orders/${order.value.id}`)
    if (order.value.status !== 'DEMO_PAID') throw new Error('订单已过期，请重新创建演示订单。')
    report.value = await api<Report>(`/reports/${report.value.id}`)
    checkout.value = false
    note.value = '演示权益已解锁。没有发生真实扣款，也不计入真实收入。'
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    orderBusy.value = false
  }
}
async function revoke() {
  if (!report.value || orderBusy.value) return
  orderBusy.value = true
  error.value = ''
  try {
    order.value = await api<Order>('/orders', {
      method: 'POST',
      body: { report_id: report.value.id },
    })
    if (order.value.status !== 'DEMO_PAID') throw new Error('未找到可撤销的演示权益。')
    await api('/refunds', {
      method: 'POST',
      body: { order_id: order.value.id, reason: '用户主动撤销体验权益' },
    })
    report.value = await api<Report>(`/reports/${report.value.id}`)
    note.value = '演示权益已撤销，没有发生实际退款。'
    order.value = null
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    orderBusy.value = false
  }
}
async function remove(id: string) {
  if (deleteId.value !== id) {
    deleteId.value = id
    return
  }
  try {
    await api(`/reports/${id}`, { method: 'DELETE' })
    history.value = history.value.filter((r) => r.id !== id)
    deleteId.value = ''
    note.value = '报告与关联演示订单已删除。'
  } catch (e) {
    error.value = (e as Error).message
  }
}
function exportReport() {
  if (!report.value?.unlocked) return
  const r = report.value
  const text = [
    `# ${r.product}：商业机会分析`,
    `生成时间：${date(r.created_at)}\n来源：${r.source}\n模式：${r.mode}\n数据类型：${r.synthetic ? '合成示例，非真实买家评论' : '用户导入，来源未独立核实'}\n有效样本：${r.valid_count}\n${r.notice}\n${r.limitation}`,
    ...r.topics.map(
      (t) =>
        `## ${t.title}\n样本归纳：${t.count} 条，${t.percent}%。${t.caution}\n\n${t.evidence.map((e) => `> [${e.id}] ${e.text}`).join('\n\n')}\n\n待验证建议：${t.opportunity}\n\n验证方法：${t.validation}`,
    ),
    `## 下一步\n${r.plan?.map((s) => `- ${s}`).join('\n')}`,
    '本报告通过模拟支付解锁，不代表真实付费或市场结论。',
  ].join('\n\n')
  saveFile(text, `商探AI_${r.id.slice(0, 8)}.md`)
}
onMounted(async () => {
  try {
    status.value = await api('/status')
    ready.value = true
    history.value = await api<HistoryItem[]>('/reports')
    if (typeof route.query.report === 'string') await openReport(route.query.report)
    else if (!historyPage.value) await loadExample()
  } catch (e) {
    error.value = (e as Error).message
  }
})
</script>

<template>
  <div class="st-workspace">
    <div v-if="error" id="st-error" class="st-message st-error" role="alert" tabindex="-1">
      {{ error }}
      <button v-if="!ready" class="st-text-button" @click="reloadNuxtApp()">重新连接</button>
    </div>
    <div v-if="note" class="st-message" role="status">{{ note }}</div>
    <template v-if="historyPage">
      <div class="st-page-heading">
        <div>
          <h1>我的报告</h1>
          <p>保留每一次观察，也保留当时的证据与边界。</p>
        </div>
        <NuxtLink class="st-primary" to="/workspace"><Plus :size="17" />新建分析</NuxtLink>
      </div>
      <p class="st-retention">
        报告与演示订单仅关联当前浏览器，最长保留 7
        天；免费实例重建可能提前清空。完整报告可下载留存。
      </p>
      <div v-if="!ready" class="st-empty">
        <LoaderCircle class="st-spin" :size="25" />
        <h2>正在读取报告…</h2>
      </div>
      <div v-else-if="!history.length" class="st-empty">
        <FileText :size="36" />
        <h2>还没有分析报告</h2>
        <p>从合成示例开始，或导入你有权使用的评论。</p>
        <NuxtLink class="st-primary" to="/workspace"
          >开始第一份分析 <ArrowRight :size="17"
        /></NuxtLink>
      </div>
      <div v-else class="st-history-list">
        <article v-for="item in history" :key="item.id">
          <FileText :size="24" />
          <div>
            <NuxtLink :to="`/workspace?report=${item.id}`">{{ item.product }}</NuxtLink>
            <p>
              {{ date(item.created_at) }}<span>{{ item.valid_count }} 条评论</span
              ><span>{{ item.synthetic ? '合成示例' : '用户导入' }}</span>
            </p>
          </div>
          <span class="st-tag">{{ item.unlocked ? '已解锁（演示）' : '免费预览' }}</span
          ><button
            class="st-icon-button"
            :aria-label="deleteId === item.id ? '确认删除报告' : '删除报告'"
            @click="remove(item.id)"
          >
            <Trash2 :size="17" /><span v-if="deleteId === item.id">确认删除</span>
          </button>
        </article>
      </div>
    </template>
    <template v-else>
      <div class="st-page-heading">
        <div>
          <h1>把消费者原话，变成下一步商业判断。</h1>
          <p>发现未被满足的需求，找到值得验证的产品改良方向。</p>
        </div>
        <span class="st-connection"
          ><span :class="{ 'st-connected': ready }" />{{
            !ready
              ? '正在连接服务'
              : status?.model_configured
                ? 'AI 已配置，按需调用'
                : '本地分析已就绪'
          }}</span
        >
      </div>
      <ol class="st-steps" aria-label="分析流程">
        <li :aria-current="step === 1 ? 'step' : undefined"><span>1</span>准备商品与评论</li>
        <li :aria-current="step === 2 ? 'step' : undefined"><span>2</span>核对样本与证据</li>
        <li :aria-current="step === 3 ? 'step' : undefined"><span>3</span>解锁行动报告</li>
      </ol>
      <div class="st-columns" :class="{ 'st-historical': historicalReport }">
        <aside v-if="historicalReport" class="st-input-panel st-history-summary">
          <h2>正在回看报告</h2>
          <template v-if="report"
            ><p class="st-history-product">{{ report.product }}</p>
            <span class="st-tag">{{ report.synthetic ? '合成示例' : '用户导入' }}</span>
            <dl>
              <dt>数据来源</dt>
              <dd>{{ report.source }}</dd>
              <dt>有效样本</dt>
              <dd>{{ report.valid_count }} 条评论</dd>
              <dt>生成时间</dt>
              <dd>{{ date(report.created_at) }}</dd>
            </dl></template
          >
          <p class="st-source-note">回看已保存快照不会再次调用模型，也不会重复创建订单。</p>
          <NuxtLink class="st-primary" to="/workspace"><Plus :size="16" />开始新的分析</NuxtLink
          ><NuxtLink class="st-history-link" to="/reports"
            >返回我的报告 <ArrowUpRight :size="14"
          /></NuxtLink>
        </aside>
        <aside v-else class="st-input-panel" aria-labelledby="st-input-title">
          <h2 id="st-input-title">从一个商品开始</h2>
          <p class="st-subtle">当前支持美国站单商品，最多 500 条评论。</p>
          <div class="st-source-tabs" role="group" aria-label="数据来源">
            <button :aria-pressed="sourceTab === 'sample'" @click="switchTab('sample')">
              先看示例</button
            ><button :aria-pressed="sourceTab === 'upload'" @click="switchTab('upload')">
              导入我的数据
            </button>
          </div>
          <template v-if="sourceTab === 'sample'"
            ><div class="st-sample">
              <FileText :size="23" />
              <div>
                <strong>宠物循环饮水机</strong>
                <p>48 条中英文合成评论</p>
              </div>
              <span class="st-tag">合成示例</span>
            </div>
            <p class="st-source-note">
              内容由商探 AI 自编，仅用于体验。并非真实买家评论或平台实时数据。
            </p></template
          >
          <template v-else
            ><label class="st-upload"
              ><FileUp :size="27" /><strong>{{ fileName || '选择 CSV 文件' }}</strong
              ><span>UTF-8 编码，最大 5MB</span
              ><input
                type="file"
                accept=".csv,text/csv"
                aria-label="上传评论 CSV"
                @change="upload" /></label
            ><button class="st-text-button" @click="template">
              <Download :size="14" />下载 CSV 模板
            </button>
            <p class="st-source-note">
              必填 review_id、text；rating 为可选 1—5 星级。商品链接仅作标识，不自动抓取。
            </p></template
          >
          <div class="st-field">
            <label for="st-product">商品名称</label
            ><input
              id="st-product"
              v-model="product"
              maxlength="160"
              placeholder="例如：宠物循环饮水机"
            />
          </div>
          <template v-if="sourceTab === 'upload'"
            ><div class="st-field">
              <label for="st-source">数据来源与授权说明</label
              ><input
                id="st-source"
                v-model="source"
                maxlength="300"
                placeholder="说明来源、获取方式及使用权限"
              />
            </div>
            <div class="st-field">
              <label for="st-date">数据获取日期（可选）</label
              ><input id="st-date" v-model="collectedAt" type="date" /></div
          ></template>
          <label class="st-check"
            ><input v-model="authorized" type="checkbox" /><span>{{
              synthetic
                ? '我了解这是合成示例，仅用于功能体验。'
                : '我有权分析这些评论，并已移除姓名、联系方式等不必要的个人信息。'
            }}</span></label
          >
          <label v-if="status?.model_configured" class="st-check st-model"
            ><input v-model="useLlm" type="checkbox" /><span
              >用 AI 生成改良建议<small
                >将所选主题的短评论发送给已配置的模型，可能产生调用费用。本站共享 30
                次/日上限。</small
              ></span
            ></label
          >
          <button class="st-primary st-run" :disabled="!canRun" @click="analyze">
            <LoaderCircle v-if="busy" class="st-spin" :size="17" /><Search v-else :size="17" />{{
              busy ? '正在分析' : report ? '重新分析当前数据' : '生成免费分析'
            }}<ArrowRight v-if="!busy" :size="17" />
          </button>
          <p class="st-input-foot">
            免费查看一项主题与原文证据。完整报告解锁目前为模拟支付，不实际收费。
          </p>
          <details class="st-data-details">
            <summary><ShieldCheck :size="15" />数据与隐私说明 <ChevronDown :size="14" /></summary>
            <p>
              评论仅用于本次分析，报告最长保留 7
              天。可在“我的报告”删除。数据关联当前浏览器；实例重建可能清空，建议下载已解锁报告。未勾选
              AI 时不发送至外部模型。请勿上传敏感信息。
            </p>
          </details>
        </aside>
        <section
          id="st-report"
          class="st-report-panel"
          tabindex="-1"
          aria-live="polite"
          :aria-busy="busy"
        >
          <div v-if="busy" class="st-loading">
            <LoaderCircle class="st-spin" :size="32" />
            <h2>让每一条建议，都能回到证据。</h2>
            <p>{{ busyStage }}</p>
            <small>刷新后可从“我的报告”查看已完成的结果；不会自动重新调用模型。</small>
          </div>
          <div v-else-if="!report" class="st-report-intro">
            <div class="st-report-cover">
              <FileText :size="40" /><span>你的第一份商业机会报告</span>
              <h2>看见问题，<br />也看见机会背后的证据。</h2>
              <p>点击左侧「生成免费分析」，从一组评论开始。</p>
            </div>
            <div class="st-report-promises">
              <div>
                <span>01</span>
                <div>
                  <h3>消费者在意什么？</h3>
                  <p>从原文归纳使用场景与需求线索。</p>
                </div>
              </div>
              <div>
                <span>02</span>
                <div>
                  <h3>产品可以怎样不同？</h3>
                  <p>把样本观察转化为待验证的改良方向。</p>
                </div>
              </div>
              <div>
                <span>03</span>
                <div>
                  <h3>下一步先验证什么？</h3>
                  <p>明确证据缺口与可以执行的验证动作。</p>
                </div>
              </div>
            </div>
            <p class="st-report-disclaimer">我们不预测销量，也不把小样本包装成市场结论。</p>
          </div>
          <template v-else>
            <div class="st-report-top">
              <div class="st-report-tags">
                <span class="st-tag">{{
                  report.synthetic ? '合成示例' : '用户导入，来源未独立核实'
                }}</span
                ><span>{{ report.mode }}</span>
              </div>
              <span class="st-subtle">{{
                report.unlocked ? '完整报告（演示解锁）' : '免费预览'
              }}</span>
            </div>
            <h2 class="st-report-title">{{ report.product }}</h2>
            <p class="st-subtle st-report-date">
              {{ date(report.created_at) }}<span>快照 {{ report.id.slice(0, 8) }}</span>
            </p>
            <dl class="st-sample-facts">
              <div>
                <dt>有效评论</dt>
                <dd>{{ report.valid_count }} <small>条</small></dd>
              </div>
              <div>
                <dt>发现主题</dt>
                <dd>{{ report.topic_count }} <small>项</small></dd>
              </div>
              <div>
                <dt>判断范围</dt>
                <dd class="st-fact-text">
                  {{ report.sample_sufficient ? '仅描述本批样本' : '样本不足，暂不排序' }}
                </dd>
              </div>
            </dl>
            <p class="st-boundary">{{ report.notice }} {{ report.limitation }}</p>
            <details class="st-provenance">
              <summary>查看数据来源与校验结果 <ChevronDown :size="14" /></summary>
              <p>
                来源：{{ report.source }}<br />数据获取日期：{{ report.collected_at
                }}<br />无效或重复评论剔除：{{
                  report.rejected.length
                }}
                条。缺少星级的评论仍计入主题归类。主题可能重叠，占比不相加为 100%。
              </p>
              <ul v-if="report.rejected.length">
                <li v-for="item in report.rejected.slice(0, 20)" :key="item.line">
                  第 {{ item.line }} 行：{{ item.reason }}
                </li>
              </ul>
            </details>
            <h3 class="st-section-heading">
              样本中的需求线索<span>{{ report.unlocked ? '全部主题' : '免费展示 1 项' }}</span>
            </h3>
            <p v-if="!report.topics.length" class="st-boundary">
              本地规则未识别出预设主题。请补充相关原文；当前结果不能说明用户没有其他需求。
            </p>
            <article v-for="topic in report.topics" :key="topic.id" class="st-topic">
              <div class="st-topic-heading">
                <h4>{{ topic.title }}</h4>
                <span
                  >{{ topic.count }} 条提及 <strong>{{ topic.percent }}%</strong></span
                >
              </div>
              <div class="st-bar" aria-hidden="true">
                <span :style="{ width: `${topic.percent}%` }" />
              </div>
              <p class="st-topic-caution">{{ topic.caution }}</p>
              <button
                class="st-evidence-toggle"
                :aria-expanded="!!expanded[topic.id]"
                @click="expanded[topic.id] = !expanded[topic.id]"
              >
                <Quote :size="15" />核对原文证据 <span>{{ topic.evidence.length }} 条引用</span
                ><ChevronDown :size="15" />
              </button>
              <div v-if="expanded[topic.id]" class="st-quotes">
                <blockquote v-for="e in topic.evidence" :key="e.id">
                  <p>{{ e.text }}</p>
                  <footer>
                    评论 {{ e.id }}<span v-if="e.rating">{{ e.rating }} / 5 星</span
                    ><span>{{ report.synthetic ? '合成示例' : '用户导入原文' }}</span>
                  </footer>
                </blockquote>
              </div>
              <div v-if="report.unlocked" class="st-opportunity">
                <span class="st-label"
                  >待验证建议{{ topic.ai_enhanced ? '，AI 辅助生成' : '' }}</span
                >
                <h5>{{ topic.opportunity }}</h5>
                <p>{{ topic.validation }}</p>
              </div>
            </article>
            <template v-if="!report.unlocked && report.topic_count > 0">
              <section v-if="!checkout" class="st-paywall">
                <LockKeyhole :size="24" />
                <h3>从需求线索，走向可执行的验证。</h3>
                <p>
                  完整报告包含全部 {{ report.topic_count }} 项主题、原文证据、差异化建议与行动计划。
                </p>
                <div class="st-paywall-bottom">
                  <div><strong>¥4.90</strong><span>单份报告演示价</span></div>
                  <button class="st-primary" :disabled="orderBusy" @click="beginCheckout">
                    {{ orderBusy ? '正在创建订单…' : '查看解锁方式' }}<ArrowRight :size="16" />
                  </button>
                </div>
                <small>仅演示一次性付费流程，不会实际扣款。支付宝正式收款尚未开通。</small>
              </section>
              <section v-else class="st-checkout">
                <h3>确认报告交付</h3>
                <dl>
                  <div>
                    <dt>内容</dt>
                    <dd>当前快照的完整分析报告</dd>
                  </div>
                  <div>
                    <dt>演示价格</dt>
                    <dd>¥4.90 CNY</dd>
                  </div>
                  <div>
                    <dt>订单</dt>
                    <dd>{{ order?.id.slice(0, 12) }}</dd>
                  </div>
                  <div>
                    <dt>售后</dt>
                    <dd>解锁后可撤销演示权益。没有真实付款或退款。</dd>
                  </div>
                </dl>
                <label class="st-check"
                  ><input v-model="checkoutAccepted" type="checkbox" /><span
                    >我理解这是模拟支付，不会跳转支付宝或实际扣款。</span
                  ></label
                >
                <div class="st-checkout-actions">
                  <button
                    class="st-primary"
                    :disabled="!checkoutAccepted || orderBusy"
                    @click="confirmDemo"
                  >
                    <LoaderCircle
                      v-if="orderBusy"
                      class="st-spin"
                      :size="16"
                    />模拟支付并解锁</button
                  ><button class="st-text-button" :disabled="orderBusy" @click="checkout = false">
                    暂不解锁
                  </button>
                </div>
              </section>
            </template>
            <template v-else-if="report.unlocked"
              ><section class="st-next-steps">
                <h3>接下来，先做这三件事。</h3>
                <ol>
                  <li v-for="item in report.plan" :key="item">{{ item }}</li>
                </ol>
                <p>
                  暂无可靠销量、市场容量与采购成本，本报告不估算收益。请补齐数据后再做投入决定。
                </p>
              </section>
              <div class="st-report-actions">
                <button class="st-primary" @click="exportReport">
                  <Download :size="16" />下载完整报告</button
                ><button class="st-text-button" :disabled="orderBusy" @click="revoke">
                  <RotateCcw :size="14" />撤销演示权益
                </button>
              </div></template
            >
            <NuxtLink to="/reports" class="st-history-link"
              >到我的报告中回看与管理 <ArrowUpRight :size="15"
            /></NuxtLink>
          </template>
        </section>
      </div>
    </template>
  </div>
</template>
