<script setup lang="ts">
import {
  ArrowRight,
  Plus,
  Trash2,
  RotateCcw,
  Play,
  SlidersHorizontal,
  FlaskConical,
  Info,
  Search,
  Sparkles,
  Check,
  LoaderCircle,
  AlertCircle,
  GitCompareArrows as GitCompareIcon,
  Quote as QuoteIcon,
  ChevronDown as ChevronDownIcon,
} from 'lucide-vue-next'
import type { Product, Hypothesis, AnalysisResult, Project } from '~/types'
import { demoProduct, demoHypotheses } from '~/data/demo'
import { mockAnalysisService, UnsupportedDemoError } from '~/services/analysis'
import { readProjects, saveProject } from '~/services/projects'
import { snapshotDto } from '~/services/serialization'
import {
  adaptResults,
  analyzeAmazon,
  ApiError,
  fetchHealth,
  fetchAnalysisTask,
} from '~/services/api'
import type { ApiHealth, ApiResult, ReviewImportPayload } from '~/types/api'
import { emptyReviewImport } from '~/services/reviewImport'
import type { ZhihuContext } from '~/types/zhihu'
import { checkedContext } from '~/services/zhihu'
const route = useRoute()
const auth = useBrowserAuth()
const zhihuContext = ref<ZhihuContext | null>(null)
const pendingZhihu = useState<{ context: ZhihuContext; claim: string } | null>(
  'pending-zhihu-context',
  () => null,
)
const productOpen = ref(true)
const focusedEvidence = ref('')
async function revealEvidence(id: string) {
  evidenceFilter.value = 'related'
  focusedEvidence.value = ''
  await nextTick()
  focusedEvidence.value = id
  await nextTick()
  const element = document.getElementById(`evidence-${id}`)
  element?.focus({ preventScroll: true })
  element?.scrollIntoView({
    block: 'nearest',
    behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
  })
}
const mode = useState<'demo' | 'live'>('analysis-mode', () => 'live')
const amazonInput = ref('')
const marketplace = ref<'US' | 'DE'>('US')
const reviewLimit = ref(2)
const sourceMode = ref<'collect' | 'import'>('import')
const importDraft = ref(emptyReviewImport())
const preparedImport = ref<ReviewImportPayload | null>(null)
watch(sourceMode, () => {
  preparedImport.value = null
})
const health = ref<ApiHealth | null>(null)
const connectionError = ref('')
const realStage = ref('准备提交分析')
const taskId = ref('')
const realData = ref<ApiResult | null>(null)
const archivedProject = ref<Project | null>(null)
const collectionSummary = computed(
  () => realData.value?.collection || archivedProject.value?.collection,
)
const applicability = computed(
  () => realData.value?.applicability || archivedProject.value?.applicability,
)
const needsReviewRecovery = computed(
  () => mode.value === 'live' && results.value.length > 0 && collectionSummary.value?.usable === 0,
)
const amazonReviewsUrl = computed(() => {
  const asin =
    realData.value?.product.asin || archivedProject.value?.sourceAsin || amazonInput.value.trim()
  return /^[A-Z0-9]{10}$/.test(asin)
    ? `https://${marketplace.value === 'DE' ? 'www.amazon.de' : 'www.amazon.com'}/product-reviews/${asin}`
    : ''
})
async function recoverReviews() {
  const title = realData.value?.product.title || product.value.name
  sourceMode.value = 'import'
  importDraft.value = { ...emptyReviewImport(), productTitle: title }
  storageMessage.value = ''
  await openImportEditor()
}
const evidenceFilter = ref<'related' | 'irrelevant'>('related')
const product = ref<Product>(structuredClone(demoProduct))
const hypotheses = ref<Hypothesis[]>(structuredClone(demoHypotheses))
const results = ref<AnalysisResult[]>([])
const selected = ref('capacity')
const busy = ref(false)
const hydrated = ref(false)
const progress = ref(0)
const error = ref('')
const storageMessage = ref('')
const savedLocally = ref(false)
const projectId = ref('')
const projectCreatedAt = ref('')
const mobileTab = ref(
  route.query.demo || route.query.project || route.query.task ? 'evidence' : 'product',
)
const dirty = ref(false)
const current = computed(() => results.value.find((r) => r.hypothesisId === selected.value))
const editingImport = computed(
  () => mode.value === 'live' && sourceMode.value === 'import' && !current.value && !busy.value,
)
async function openImportEditor() {
  if (results.value.length) {
    results.value = []
    realData.value = null
    archivedProject.value = null
    savedLocally.value = false
    dirty.value = true
    taskId.value = ''
  }
  mobileTab.value = 'evidence'
  await nextTick()
  document.getElementById('review-import-editor')?.scrollIntoView({ block: 'start' })
}
function reviewProductDetails() {
  mobileTab.value = 'product'
  productOpen.value = true
}
const visibleEvidence = computed(
  () =>
    current.value?.evidence.filter((e) =>
      evidenceFilter.value === 'irrelevant'
        ? e.judgment === 'irrelevant'
        : e.judgment !== 'irrelevant',
    ) || [],
)
const selectedHypothesis = computed(() => hypotheses.value.find((h) => h.id === selected.value))
const steps = ['检查演示资料', '匹配预设证据', '整理验证建议']
async function checkConnection() {
  connectionError.value = ''
  health.value = null
  try {
    health.value = await fetchHealth()
  } catch (e) {
    connectionError.value = e instanceof ApiError ? e.message : '后端连接失败。'
  }
}
watch(mode, (value) => {
  preparedImport.value = null
  productOpen.value = true
  archivedProject.value = null
  results.value = []
  realData.value = null
  error.value = ''
  storageMessage.value = ''
  savedLocally.value = false
  projectId.value = ''
  projectCreatedAt.value = ''
  taskId.value = ''
  if (value === 'live') void checkConnection()
})
watch([selected, mode], () => {
  evidenceFilter.value = 'related'
  focusedEvidence.value = ''
})
let timer: ReturnType<typeof setInterval> | undefined
watch(
  [product, hypotheses, amazonInput, marketplace, reviewLimit, sourceMode, importDraft],
  () => {
    if (results.value.length) {
      results.value = []
      dirty.value = true
    }
    error.value = ''
  },
  { deep: true },
)
onBeforeUnmount(() => clearInterval(timer))
function reset() {
  zhihuContext.value = null
  sourceMode.value = 'import'
  importDraft.value = emptyReviewImport()
  preparedImport.value = null
  productOpen.value = true
  product.value = structuredClone(demoProduct)
  hypotheses.value = structuredClone(demoHypotheses)
  results.value = []
  selected.value = 'capacity'
  error.value = ''
  dirty.value = false
  projectId.value = ''
  projectCreatedAt.value = ''
  storageMessage.value = ''
  savedLocally.value = false
  realData.value = null
  taskId.value = ''
  mode.value = 'demo'
  archivedProject.value = null
  mobileTab.value = 'product'
}
function add() {
  if (hypotheses.value.length >= 5) return
  const id = `custom-${Date.now()}`
  hypotheses.value.push({ id, text: '' })
  selected.value = id
}
function remove(id: string) {
  hypotheses.value = hypotheses.value.filter((h) => h.id !== id)
  if (selected.value === id) selected.value = hypotheses.value[0]?.id || ''
}
function selectHypothesis(id: string) {
  selected.value = id
  mobileTab.value = 'evidence'
}
function startAnalysis() {
  mobileTab.value = 'evidence'
  void analyze()
}
function switchToLive() {
  mode.value = 'live'
  sourceMode.value = 'import'
  if (!importDraft.value.productTitle) importDraft.value.productTitle = product.value.name
  mobileTab.value = 'product'
}
async function analyze() {
  const runMode = mode.value
  archivedProject.value = null
  error.value = ''
  storageMessage.value = ''
  savedLocally.value = false
  if (
    runMode === 'demo' &&
    (!product.value.name.trim() ||
      !product.value.description.trim() ||
      !product.value.market.trim() ||
      !hypotheses.value.length ||
      hypotheses.value.some((h) => !h.text.trim()))
  ) {
    error.value = '请填写产品名称、商品简介、目标市场和每条卖点假设。'
    return
  }
  if (
    runMode === 'live' &&
    (!amazonInput.value.trim() ||
      !product.value.market.trim() ||
      hypotheses.value.length < 3 ||
      hypotheses.value.some((h) => !h.text.trim()))
  ) {
    error.value = '请填写 Amazon ASIN 或商品链接、目标市场及 3–5 条非空卖点假设。'
    return
  }
  results.value = []
  busy.value = true
  progress.value = 0
  dirty.value = false
  if (runMode === 'demo')
    timer = setInterval(() => (progress.value = Math.min(2, progress.value + 1)), 550)
  try {
    if (runMode === 'live') {
      if (sourceMode.value === 'import' && !preparedImport.value) {
        error.value = '请先预览并确认要导入的评论。'
        return
      }
      realStage.value = '提交任务并检查服务配置'
      const task = await analyzeAmazon(
        {
          asin_or_url:
            sourceMode.value === 'import'
              ? preparedImport.value!.reviews[0]!.asin
              : amazonInput.value,
          marketplace: marketplace.value,
          target_market: product.value.market,
          hypotheses: snapshotDto(hypotheses.value),
          max_reviews:
            sourceMode.value === 'import'
              ? preparedImport.value!.reviews.length
              : reviewLimit.value,
          zhihu_context: zhihuContext.value ? snapshotDto(zhihuContext.value) : null,
        },
        (update) => {
          realStage.value = update.stage
          taskId.value = update.id
        },
        sourceMode.value === 'import' ? snapshotDto(preparedImport.value!) : null,
      )
      const data = task.result!
      realData.value = data
      product.value = {
        ...product.value,
        name: data.product.title || '商品标题未提供',
        description: data.product.description || '数据源未提供描述',
      }
      await nextTick()
      results.value = adaptResults(data)
    } else
      results.value = await mockAnalysisService.analyze(
        snapshotDto(product.value),
        snapshotDto(hypotheses.value),
      )
    if (!results.value.some((r) => r.hypothesisId === selected.value))
      selected.value = hypotheses.value[0]!.id
    productOpen.value = false
    projectId.value = projectId.value || crypto.randomUUID()
    projectCreatedAt.value = projectCreatedAt.value || new Date().toISOString()
    const project: Project = {
      zhihuContext: runMode === 'live' ? snapshotDto(zhihuContext.value) : null,
      id: projectId.value,
      name: `${product.value.name} · 卖点验证`,
      product: snapshotDto(product.value),
      hypotheses: snapshotDto(hypotheses.value),
      results: snapshotDto(results.value),
      createdAt: projectCreatedAt.value,
      status: 'complete',
      mode: runMode,
      ...(runMode === 'live' && realData.value
        ? {
            sourceAsin: realData.value.product.asin,
            marketplace: realData.value.product.marketplace,
            taskId: taskId.value,
            applicability: realData.value.applicability,
            collection: realData.value.collection,
          }
        : {}),
    }
    try {
      saveProject(project)
      savedLocally.value = true
      storageMessage.value =
        runMode === 'live'
          ? '分析摘要已保存到本地历史；原始数据保留在后端。'
          : '已保存到本地历史项目'
    } catch {
      storageMessage.value = '结果已生成，但本地保存失败。请检查浏览器存储权限或历史数据。'
    }
  } catch (e) {
    error.value =
      e instanceof UnsupportedDemoError || e instanceof ApiError
        ? e.message
        : runMode === 'live'
          ? '真实分析失败，未展示替代结论。'
          : '模拟服务暂时不可用，请恢复演示资料后重试。'
    if (e instanceof ApiError && e.taskId) taskId.value = e.taskId
  } finally {
    clearInterval(timer)
    busy.value = false
    if (auth.session.value.authenticated) void auth.refresh()
  }
}
onMounted(async () => {
  hydrated.value = true
  if (typeof route.query.task === 'string') {
    mode.value = 'live'
    await nextTick()
    try {
      const task = await fetchAnalysisTask(route.query.task)
      if (task.status !== 'complete' || !task.result || !task.request)
        throw new Error('该采集结果尚未完成，请先核对任务状态。')
      const data = task.result
      zhihuContext.value = checkedContext(task.request.zhihu_context)
      product.value = {
        ...product.value,
        name: data.product.title || data.product.asin,
        description: data.product.description || '描述未提供',
        market: task.request.target_market,
      }
      hypotheses.value = task.request.hypotheses
      amazonInput.value = data.product.asin
      marketplace.value = data.product.marketplace
      reviewLimit.value = task.request.max_reviews
      await nextTick()
      realData.value = data
      results.value = adaptResults(data)
      selected.value = hypotheses.value[0]?.id || ''
      taskId.value = task.id
      productOpen.value = false
      projectId.value = task.id
      projectCreatedAt.value = task.created_at
      dirty.value = false
      const project: Project = {
        zhihuContext: snapshotDto(zhihuContext.value),
        id: task.id,
        name: `${product.value.name} · 真实采集快照`,
        product: snapshotDto(product.value),
        hypotheses: snapshotDto(hypotheses.value),
        results: snapshotDto(results.value),
        createdAt: task.created_at,
        status: 'complete',
        mode: 'live',
        sourceAsin: data.product.asin,
        marketplace: data.product.marketplace,
        taskId: task.id,
        applicability: data.applicability,
        collection: data.collection,
      }
      try {
        saveProject(project)
        savedLocally.value = true
        storageMessage.value = '已加载真实采集快照并保存到本地历史；未发起新采集。'
      } catch {
        storageMessage.value = '真实采集快照已加载，但本地保存失败。'
      }
    } catch (e) {
      error.value = e instanceof Error ? e.message : '无法读取已保存的真实采集结果。'
    }
  } else if (route.query.project) {
    try {
      const p = readProjects().find((p) => p.id === route.query.project)
      if (!p) {
        error.value = '未找到这个本地项目，请前往历史项目重新选择。'
        return
      }
      product.value = p.product
      hypotheses.value = p.hypotheses
      zhihuContext.value = checkedContext(p.zhihuContext)
      mode.value = p.mode || 'demo'
      if (p.sourceAsin) amazonInput.value = p.sourceAsin
      if (p.marketplace) marketplace.value = p.marketplace
      await nextTick()
      results.value = p.results
      savedLocally.value = true
      productOpen.value = false
      selected.value = p.hypotheses[0]?.id || ''
      projectId.value = p.id
      projectCreatedAt.value = p.createdAt
      taskId.value = p.taskId || ''
      archivedProject.value = p
      dirty.value = false
    } catch (e) {
      error.value = e instanceof Error ? e.message : '无法读取项目，请在历史项目中重试。'
    }
  } else if (route.query.from === 'zhihu') {
    const pending = pendingZhihu.value
    if (pending && checkedContext(pending.context)) {
      mode.value = 'live'
      await nextTick()
      zhihuContext.value = checkedContext(pending.context)
      sourceMode.value = 'import'
      amazonInput.value = ''
      importDraft.value = emptyReviewImport()
      product.value = { ...product.value, name: '待填写商品', description: '' }
      hypotheses.value = [
        { id: 'zhihu-claim', text: pending.claim },
        { id: 'additional-1', text: '' },
        { id: 'additional-2', text: '' },
      ]
      selected.value = 'zhihu-claim'
      mobileTab.value = 'product'
      pendingZhihu.value = null
    } else error.value = '本次知乎来源未保留。请返回“知乎观点入口”重新选择；未自动恢复其他观点。'
  } else if (route.query.demo || route.query.mode === 'demo') {
    mode.value = 'demo'
    if (route.query.demo) {
      selected.value = 'compartments'
      await analyze()
    }
  } else {
    mode.value = 'live'
    product.value = { ...product.value, name: '待填写商品', description: '' }
  }
  void checkConnection()
})
</script>

<template>
  <!-- THESIS: A research workspace where every judgment leads back to evidence.
 OWN-WORLD: Neutral paper, charcoal type, teal selection, restrained source metadata.
 STORY: Select a hypothesis, inspect opposing voices, define the next experiment.
 FIRST VIEWPORT: Project context above a hypothesis sidebar, dominant evidence canvas and validation plan.
 FORM: User-approved Dovetail/Condens structure, Looppanel citations, PickFu planning; fixed brief, no random seed.
 FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md -->
  <div class="workspace-page">
    <div class="project-breadcrumb">
      <NuxtLink to="/projects">我的研究项目</NuxtLink><span>/</span
      ><strong>{{ product.name }}</strong>
    </div>
    <div class="page-title-row">
      <div>
        <h1>卖点验证工作台</h1>
      </div>
      <div class="mode-controls">
        <div class="mode-switch" role="group" aria-label="分析模式">
          <button
            :class="{ active: mode === 'demo' }"
            :disabled="busy || !hydrated"
            @click="mode = 'demo'"
          >
            演示模式</button
          ><button
            :class="{ active: mode === 'live' }"
            :disabled="busy || !hydrated"
            @click="mode = 'live'"
          >
            真实分析模式
          </button>
        </div>
        <a
          v-if="health?.preview_task_id"
          :href="`/workspace?task=${health.preview_task_id}`"
          class="text-button"
          >{{
            health.preview_ai_available ? '查看已保存的真实 AI 结果' : '查看已保存的采集资料'
          }}</a
        >
        <button class="button secondary small reset-button" :disabled="busy" @click="reset">
          <RotateCcw :size="14" />恢复演示资料
        </button>
      </div>
    </div>
    <div class="project-context">
      <span class="context-product"><GitCompareIcon :size="15" />{{ product.name }}</span
      ><span>{{
        mode === 'demo'
          ? '海外英文电商市场'
          : marketplace === 'US'
            ? '美国站（US）'
            : '德国站（DE）'
      }}</span
      ><span>{{ hypotheses.length }} 条卖点假设</span
      ><span class="context-save"
        ><Check v-if="results.length && savedLocally" :size="14" />{{
          needsReviewRecovery
            ? '等待导入真实评论'
            : results.length
              ? savedLocally
                ? '分析完成 · 本地保存'
                : '分析完成 · 未保存'
              : '准备验证'
        }}</span
      >
    </div>
    <div class="workspace-notice">
      <FlaskConical v-if="mode === 'demo'" :size="15" /><Info v-else :size="15" />
      <p v-if="mode === 'demo'">
        <strong>演示模式 · Mock 数据</strong>所有评论均为模拟示例，仅用于体验证据验证流程。
      </p>
      <p v-else-if="editingImport">
        <strong>浏览器评论导入</strong>读取、编辑和预览不调用
        AI。核对后点击“分析已导入评论”，才会提交选定评论；本次不调用远端采集接口。
      </p>
      <p v-else-if="route.query.task">
        <strong>{{
          realData?.source.includes('浏览器') ? '真实评论分析 · 浏览器导入' : '真实采集快照'
        }}</strong>
        本页只读取已保存结果，不触发新采集。
        <template v-if="realData">
          本批有效评论 {{ realData.collection.usable }} 条；小样本不代表市场整体。
          <span v-if="!realData.collection.usable">本次尚未取得可用评论。</span>
        </template>
      </p>
      <p v-else>
        <strong>真实分析模式</strong>使用后端 Amazon
        数据与模型；未配置或失败时，不展示模拟结论。站点不证明评论者国籍。
      </p>
    </div>
    <section v-if="needsReviewRecovery" class="review-recovery" aria-label="评论采集恢复">
      <h2>商品资料已保留，补上真实评论就能继续</h2>
      <p>
        {{
          collectionSummary?.review_access === 'login_required'
            ? 'Amazon 要求登录后查看评论，远端采集未能取得正文。'
            : collectionSummary?.review_access === 'blocked'
              ? 'Amazon 阻止了本次远端评论访问。'
              : '本次尚未取得可用评论。'
        }}
        你可以在本机浏览器打开该商品，看到评论正文后保存页面并在导入区读取，或直接粘贴评论。浏览器登录不会同步给采集服务器。
      </p>
      <div>
        <a
          v-if="amazonReviewsUrl"
          :href="amazonReviewsUrl"
          class="button secondary small"
          target="_blank"
          rel="noopener noreferrer"
          >打开这个商品的 Amazon 评论页 ↗</a
        ><button class="button primary small" @click="recoverReviews">
          保留商品，改用浏览器评论
        </button>
      </div>
      <p class="field-hint">
        这一步不重新采集、不调用 AI，也不要求提供 Amazon 密码或 Cookie。商品、站点和卖点假设会保留。
      </p>
    </section>
    <div class="mobile-tabs" role="tablist" aria-label="工作台区域">
      <button
        v-for="tab in [
          { id: 'product', label: '产品与假设' },
          { id: 'evidence', label: '证据对照' },
          { id: 'action', label: '验证建议' },
        ]"
        :key="tab.id"
        role="tab"
        :aria-selected="mobileTab === tab.id"
        :class="{ active: mobileTab === tab.id }"
        @click="mobileTab = tab.id"
      >
        {{ tab.label }}
      </button>
    </div>
    <ZhihuContextPanel v-if="zhihuContext && mode === 'live'" :context="zhihuContext" />
    <div class="workbench">
      <section
        class="work-panel product-panel"
        :class="{ 'mobile-visible': mobileTab === 'product' }"
      >
        <div class="panel-heading">
          <h2>产品与假设</h2>
          <span class="panel-hint">研究范围</span>
        </div>
        <div class="product-content">
          <div class="product-identity">
            <span class="product-monogram">收</span>
            <div>
              <strong>{{ mode === 'demo' ? product.name : amazonInput }}</strong><small>{{
                mode === 'demo' ? product.category : 'Amazon 商品研究'
              }}</small>
            </div>
          </div>
          <button
            class="product-disclosure"
            :aria-expanded="productOpen"
            :disabled="busy"
            @click="productOpen = !productOpen"
          >
            <SlidersHorizontal :size="14" />编辑产品资料<span>{{
              productOpen ? '收起' : '展开'
            }}</span>
          </button>
          <fieldset :disabled="busy || !hydrated">
            <legend class="sr-only">产品资料与卖点假设</legend>
            <div v-show="productOpen" class="product-fields">
              <AmazonSourceForm
                v-if="mode === 'live'"
                v-model="amazonInput"
                v-model:marketplace="marketplace"
                v-model:limit="reviewLimit"
                v-model:source-mode="sourceMode"
                :health="health"
                :error="connectionError"
                @check="checkConnection"
              />
              <div v-if="mode === 'live' && sourceMode === 'import'" class="import-entry">
                <p class="field-hint">先核对商品与卖点，再进入评论编辑区。</p>
                <button type="button" class="button secondary small" @click="openImportEditor">
                  填写与预览评论
                </button>
              </div>
              <template v-if="mode === 'demo'"
                ><label class="field-label" for="product-name">产品名称 *</label
                ><input
                  id="product-name"
                  v-model="product.name"
                  maxlength="80"
                  placeholder="请输入产品名称"
                /><label class="field-label" for="product-description">商品简介 *</label
                ><textarea
                  id="product-description"
                  v-model="product.description"
                  rows="3"
                  maxlength="600"
                  placeholder="描述用途、功能和目标人群"
                /></template
              ><label class="field-label" for="product-market">目标市场 *</label
              ><input id="product-market" v-model="product.market" maxlength="100" />
              <p class="field-hint">英文评论不等于特定国家的消费者反馈。</p>
              <div v-if="mode === 'demo'" class="form-grid">
                <div>
                  <label class="field-label" for="product-category">商品类别</label
                  ><select id="product-category" v-model="product.category">
                    <option>旅行与收纳</option>
                    <option>家居用品</option>
                    <option>数码配件</option>
                    <option>其他消费品</option>
                  </select>
                </div>
                <div>
                  <label class="field-label" for="product-channel">销售渠道</label
                  ><select id="product-channel" v-model="product.channel">
                    <option>跨境电商平台</option>
                    <option>品牌独立站</option>
                    <option>线下零售</option>
                  </select>
                </div>
              </div>
            </div>
            <div class="hypothesis-heading">
              <h3>待验证卖点</h3>
              <span>{{ hypotheses.length }} / 5</span>
            </div>
            <div class="hypothesis-list">
              <div
                v-for="(h, index) in hypotheses"
                :key="h.id"
                class="hypothesis-card"
                :class="{ selected: selected === h.id }"
              >
                <div class="hypothesis-top">
                  <button
                    :aria-label="`选择卖点 ${index + 1}`"
                    :aria-pressed="selected === h.id"
                    @click="selectHypothesis(h.id)"
                  >
                    <span class="hypothesis-number">{{
                      String(index + 1).padStart(2, '0')
                    }}</span><span>卖点假设</span
                    ><ArrowRight v-if="selected === h.id" :size="14" /></button
                  ><button
                    class="icon-button delete-hypothesis"
                    :aria-label="`删除卖点 ${index + 1}`"
                    :disabled="hypotheses.length <= 1"
                    @click="remove(h.id)"
                  >
                    <Trash2 :size="13" />
                  </button>
                </div>
                <input
                  v-model="h.text"
                  :aria-label="`卖点 ${index + 1} 内容`"
                  maxlength="100"
                  placeholder="输入你的卖点假设"
                  @focus="selected = h.id"
                /><EvidenceStatus
                  v-if="results.find((r) => r.hypothesisId === h.id)"
                  :status="results.find((r) => r.hypothesisId === h.id)!.status"
                />
              </div>
            </div>
            <button class="add-hypothesis" :disabled="hypotheses.length >= 5" @click="add">
              <Plus :size="15" />添加卖点假设
            </button>
          </fieldset>
          <button
            v-if="!editingImport"
            class="button primary full-width analyze-button"
            :disabled="
              busy || !hydrated || (mode === 'live' && sourceMode === 'import' && !preparedImport)
            "
            @click="startAnalysis"
          >
            <LoaderCircle v-if="busy" :size="16" class="spin" /><Play v-else :size="14" />{{
              busy
                ? mode === 'live'
                  ? sourceMode === 'import'
                    ? '正在分析导入评论…'
                    : '正在采集与分析…'
                  : '正在模拟分析…'
                : mode === 'live'
                  ? sourceMode === 'import'
                    ? '分析已导入评论'
                    : '开始真实分析'
                  : '开始模拟分析'
            }}
          </button>
          <button
            v-if="mode === 'demo'"
            class="button secondary full-width live-entry-button"
            :disabled="busy || !hydrated"
            @click="switchToLive"
          >
            改用真实 AI 分析 <ArrowRight :size="15" />
          </button>
          <p v-if="!editingImport" class="privacy-note">
            {{
              mode === 'demo'
                ? '本地保存 · 不调用真实 AI'
                : health?.model_authorized
                  ? '评论会提交至后端配置的模型。'
                  : 'AI 未启用，本次仅展示采集原文。'
            }}
          </p>
        </div>
        <div class="research-boundary">
          <Info :size="15" />
          <div>
            <p>验证卖点假设，保留判断边界。</p>
            <NuxtLink to="/research" class="text-button"
              >查找中文经验与监管资料 <ArrowRight :size="14"
            /></NuxtLink>
          </div>
        </div>
      </section>
      <section
        class="work-panel evidence-panel"
        :class="{ 'mobile-visible': mobileTab === 'evidence' }"
      >
        <div class="panel-heading">
          <h2><Search :size="16" />{{ editingImport ? '导入评论' : '证据对照' }}</h2>
          <span class="panel-hint">原文 → 判断</span>
        </div>
        <div v-if="busy" class="state-block loading-state" role="status" aria-live="polite">
          <LoaderCircle :size="30" class="spin" />
          <h3>{{ mode === 'live' ? realStage : '正在整理模拟证据' }}</h3>
          <p>
            {{
              mode === 'live'
                ? '进度来自后端任务。请勿重复提交，避免重复采集或模型费用。'
                : '正在匹配预设演示证据，不调用真实 AI 或实时检索。'
            }}
          </p>
          <p v-if="mode === 'live' && taskId" class="task-id">任务：{{ taskId }}</p>
          <ol v-if="mode === 'demo'">
            <li v-for="(step, i) in steps" :key="step" :class="{ 'step-done': progress >= i }">
              <Check v-if="progress > i" :size="14" /><LoaderCircle
                v-else-if="progress === i"
                :size="14"
                class="spin"
              /><span v-else class="step-dot"></span>{{ step }}
            </li>
          </ol>
        </div>
        <div v-else-if="editingImport" id="review-import-editor" class="import-canvas">
          <p v-if="error" class="import-submit-error" role="alert">{{ error }}</p>
          <p v-if="error && taskId" class="task-id">
            任务：{{ taskId }}。重新提交前请先核对该任务，避免重复调用。
          </p>
          <ReviewImportForm
            v-model="importDraft"
            :asin="amazonInput"
            :marketplace="marketplace"
            :max-reviews="health?.max_reviews || 2"
            @ready="preparedImport = $event"
          />
          <div class="import-submit-actions">
            <button
              type="button"
              class="button primary"
              :disabled="!preparedImport || !hydrated"
              @click="startAnalysis"
            >
              分析已导入评论
            </button>
            <button type="button" class="text-button" @click="reviewProductDetails">
              核对商品与卖点
            </button>
          </div>
          <p class="field-hint">未提交的评论仅保留在当前页面。提交后由模型分析，会使用模型额度。</p>
        </div>
        <div v-else-if="error" class="state-block error-state" role="alert">
          <AlertCircle :size="30" />
          <h3>当前无法生成分析</h3>
          <p>{{ error }}</p>
          <p v-if="mode === 'live' && taskId" class="task-id">
            任务：{{ taskId }}。重新提交前请先核对该任务。
          </p>
          <button v-if="mode === 'demo'" class="button primary small" @click="switchToLive">
            保留输入，切换真实分析
          </button>
          <button v-if="mode === 'demo'" class="button secondary small" @click="reset">
            恢复演示资料</button
          ><NuxtLink to="/projects" class="text-link"
            >查看历史项目 <ArrowRight :size="14"
          /></NuxtLink>
        </div>
        <div v-else-if="!current" class="state-block evidence-welcome">
          <div class="empty-icon"><GitCompareIcon :size="26" /></div>
          <h3>{{ dirty ? '资料已修改，请重新分析' : '让消费者的原话，检验你的判断。' }}</h3>
          <p>
            {{
              mode === 'live'
                ? '填写 Amazon 商品与卖点，提交后查看原始评论、AI 立场判断和证据缺口。'
                : '检查“产品与假设”中的资料，开始模拟分析。你会看到支持、冲突与不足三种不同结果。'
            }}
          </p>
          <div class="empty-statuses">
            <EvidenceStatus status="supported" /><EvidenceStatus status="conflict" /><EvidenceStatus
              status="insufficient"
            />
          </div>
          <div class="welcome-process">
            <span>选择一个卖点</span><ArrowRight :size="14" /><span>对照原始证据</span
            ><ArrowRight :size="14" /><span>确定下一步</span>
          </div>
          <p class="welcome-note">
            {{
              mode === 'demo'
                ? '自定义商品请切换真实分析模式，演示答案不会套用到其他商品。'
                : '需要数据源与模型授权，缺少配置时会返回真实错误。'
            }}
          </p>
        </div>
        <div v-else class="evidence-content">
          <div class="evidence-result-heading">
            <div class="section-line">
              <span class="help-text">当前验证的假设</span
              ><EvidenceStatus :status="current.status" />
            </div>
            <h2>{{ selectedHypothesis?.text }}</h2>
          </div>
          <div class="finding-summary">
            <div class="finding-label">
              <Sparkles :size="15" /><span>{{
                current.analysisKind === 'system'
                  ? '系统检查 · 未执行 AI'
                  : mode === 'live'
                    ? 'AI 立场判断 · 样本汇总'
                    : '演示分析 · Mock 数据'
              }}</span>
            </div>
            <h3>{{ needsReviewRecovery ? '评论尚未就绪，先补上原文。' : current.summary }}</h3>
            <div
              v-if="current.evidence.some((e) => e.judgment !== 'irrelevant')"
              class="citation-line"
            >
              <span>依据来自</span
              ><button
                v-for="(ev, index) in current.evidence.filter((e) => e.judgment !== 'irrelevant')"
                :key="ev.id"
                :aria-label="`查看证据 ${index + 1}`"
                :class="{ active: focusedEvidence === ev.id }"
                @click="revealEvidence(ev.id)"
              >
                <QuoteIcon :size="11" />{{ index + 1 }}</button
              ><span>点击定位原文</span>
            </div>
          </div>
          <p v-if="applicability" class="scope-line">{{ applicability }}</p>
          <DecisionTrace v-if="current.decision" :decision="current.decision" />
          <p v-else-if="mode === 'demo'" class="scope-line">
            当前为预设演示场景；真实分析会先去重，再检查至少 30 条有明确立场的样本。
          </p>
          <p v-if="collectionSummary" class="scope-line">
            返回 {{ collectionSummary.returned }} 条 · 有效 {{ collectionSummary.usable }} 条 · 去重
            {{ collectionSummary.duplicates }} 条<span
              v-if="collectionSummary.mismatched_marketplace"
            >
              · 排除其他站点 {{ collectionSummary.mismatched_marketplace }} 条</span
            >。实际费用尚未核对账单。
          </p>
          <div class="evidence-toolbar">
            <div class="evidence-counts">
              <span
                ><i class="count-dot positive"></i
                >{{ current.evidence.filter((e) => e.judgment === 'support').length }} 支持</span
              ><span
                ><i class="count-dot negative"></i
                >{{ current.evidence.filter((e) => e.judgment === 'oppose').length }} 反对</span
              ><span><i class="count-dot missing"></i>{{ current.gaps.length }} 信息缺口</span>
            </div>
            <span class="help-text">{{ mode === 'live' ? '单商品样本' : '模拟样本' }}</span>
          </div>
          <div v-if="mode === 'live' && current.evidence.length" class="evidence-filter">
            <button
              :class="{ active: evidenceFilter === 'related' }"
              @click="evidenceFilter = 'related'"
            >
              相关证据（含中立）</button
            ><button
              :class="{ active: evidenceFilter === 'irrelevant' }"
              @click="evidenceFilter = 'irrelevant'"
            >
              不相关（{{ current.evidence.filter((e) => e.judgment === 'irrelevant').length }}）
            </button>
          </div>
          <div v-if="visibleEvidence.length" class="section-line evidence-section-heading">
            <h3>
              {{ current.status === 'conflict' ? '不同观点，放在一起看' : '与假设相关的证据' }}
            </h3>
            <span class="help-text"
              >{{ visibleEvidence.length }} 条{{
                mode === 'live' ? '原始评论记录' : '模拟示例'
              }}</span
            >
          </div>
          <div class="evidence-cards" :class="{ 'side-by-side': current.status === 'conflict' }">
            <EvidenceCard
              v-for="(ev, index) in visibleEvidence"
              :key="ev.id"
              :evidence="ev"
              :index="index + 1"
              :focused="focusedEvidence === ev.id"
            />
          </div>
          <p v-if="mode === 'live' && !visibleEvidence.length" class="no-related">
            {{
              evidenceFilter === 'irrelevant'
                ? '本批次没有判为不相关的评论。'
                : '本批次没有讨论此卖点的相关评论。可切换查看不相关记录及排除理由。'
            }}
          </p>
          <div class="analysis-explanation">
            <h3>为什么这样判断？</h3>
            <p>{{ current.explanation }}</p>
          </div>
          <div class="gap-panel">
            <h3>
              <Info :size="16" />{{
                current.status === 'insufficient'
                  ? '没有足够证据，也是一种重要发现。'
                  : '结论的边界：还缺少什么？'
              }}
            </h3>
            <ul>
              <li v-for="gap in current.gaps" :key="gap">{{ gap }}</li>
            </ul>
            <p v-if="current.status === 'insufficient'">
              当前无法判断；请先收集所需信息，再形成市场结论。
            </p>
          </div>
          <details class="level-legend">
            <summary>证据分类说明：L1 / L2 / L3 <ChevronDownIcon :size="13" /></summary>
            <p>
              <strong>L1</strong> 消费者直接反馈 · <strong>L2</strong> 行业从业者经验 ·
              <strong>L3</strong> 官方统计与市场背景。
            </p>
            <p>
              这是用途分类，不是权威性排名。{{
                mode === 'demo'
                  ? '当前仅含模拟 L1，未采集知乎或官方统计。'
                  : zhihuContext
                    ? '当前判定仅使用 Amazon L1 评论；上方知乎观点只作为问题背景。'
                    : '当前仅使用 Amazon L1 评论，不含知乎数据。'
              }}
            </p>
          </details>
        </div>
        <div v-if="storageMessage" class="storage-note" role="status">
          <Check :size="13" />{{ storageMessage }}
        </div>
      </section>
      <section
        class="work-panel action-panel"
        :class="{ 'mobile-visible': mobileTab === 'action' }"
      >
        <div class="panel-heading">
          <h2><FlaskConical :size="16" />下一步验证建议</h2>
          <span class="plan-indicator">草案</span>
        </div>
        <ValidationPanel v-if="current && !busy" :key="current.hypothesisId" :result="current" />
        <div v-else class="state-block action-empty">
          <div class="empty-icon"><FlaskConical :size="24" /></div>
          <h3>每个发现，都有下一步。</h3>
          <p>分析完成后，将生成访谈问题、待测试文案和行动清单。</p>
          <div class="plan-skeleton">
            <span>消费者访谈</span><span>A/B 文案对比</span><span>验证行动清单</span>
          </div>
        </div>
      </section>
    </div>
    <ZhihuDiscussionDraft
      v-if="zhihuContext && mode === 'live' && results.length && !busy"
      :context="zhihuContext"
      :hypotheses="hypotheses"
      :results="results"
      :product="product.name"
    />
    <p class="workspace-bottom">
      <Info :size="13" />{{
        mode === 'demo' ? '模拟示例不构成市场结论。' : '单商品小样本不代表市场整体偏好。'
      }}英文不代表特定国家；请始终结合来源与样本范围判断。
    </p>
  </div>
</template>

<style scoped>
.review-recovery {
  padding: 24px;
  background: #fff;
  border: 1px solid #c3d5d0;
  border-radius: 12px;
  margin: 20px 0;
}
.review-recovery h2 {
  font-size: 18px;
  font-weight: 650;
}
.review-recovery p {
  margin: 12px 0;
  font-size: 14px;
  line-height: 1.8;
  color: var(--muted);
  max-width: 85ch;
}
.review-recovery > div {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.import-entry {
  margin-top: 16px;
}
.import-entry .button {
  margin-top: 8px;
}
.import-canvas {
  padding: 24px;
}
.import-submit-actions {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  margin-top: 24px;
}
.import-submit-error {
  color: #973b3b;
  padding-bottom: 16px;
  font-size: 14px;
}
@media (max-width: 767px) {
  .import-canvas {
    padding: 18px;
  }
}
</style>
