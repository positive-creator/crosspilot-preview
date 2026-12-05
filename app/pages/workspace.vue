<script setup lang="ts">
import {
  ArrowRight,
  Plus,
  Trash2,
  SlidersHorizontal,
  FlaskConical,
  Info,
  Search,
  Sparkles,
  Check,
  LoaderCircle,
  AlertCircle,
  Quote as QuoteIcon,
} from 'lucide-vue-next'
import type { Product, Hypothesis, AnalysisResult, Project } from '~/types'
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
const mode = ref<'live'>('live')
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
const blankProduct = (): Product => ({
  name: '',
  description: '',
  market: '',
  category: '',
  channel: '',
})
const blankHypotheses = (): Hypothesis[] => [1, 2, 3].map((n) => ({ id: `claim-${n}`, text: '' }))
const product = ref<Product>(blankProduct())
const hypotheses = ref<Hypothesis[]>(blankHypotheses())
const results = ref<AnalysisResult[]>([])
const selected = ref('claim-1')
const busy = ref(false)
const hydrated = ref(false)
const error = ref('')
const storageMessage = ref('')
const savedLocally = ref(false)
const projectId = ref('')
const projectCreatedAt = ref('')
const mobileTab = ref(route.query.project || route.query.task ? 'evidence' : 'product')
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
async function checkConnection() {
  connectionError.value = ''
  health.value = null
  try {
    health.value = await fetchHealth()
  } catch (e) {
    connectionError.value = e instanceof ApiError ? e.message : '后端连接失败。'
  }
}
watch([selected, mode], () => {
  evidenceFilter.value = 'related'
  focusedEvidence.value = ''
})
watch(
  [product, hypotheses, amazonInput, marketplace, reviewLimit, sourceMode, importDraft],
  () => {
    if (results.value.length) {
      results.value = []
      dirty.value = true
      realData.value = null
      archivedProject.value = null
      savedLocally.value = false
    }
    error.value = ''
  },
  { deep: true },
)
function reset() {
  zhihuContext.value = null
  sourceMode.value = 'import'
  importDraft.value = emptyReviewImport()
  preparedImport.value = null
  productOpen.value = true
  product.value = blankProduct()
  hypotheses.value = blankHypotheses()
  results.value = []
  selected.value = 'claim-1'
  error.value = ''
  dirty.value = false
  projectId.value = ''
  projectCreatedAt.value = ''
  storageMessage.value = ''
  savedLocally.value = false
  realData.value = null
  taskId.value = ''
  amazonInput.value = ''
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
async function analyze() {
  const runMode = mode.value
  archivedProject.value = null
  error.value = ''
  storageMessage.value = ''
  savedLocally.value = false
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
  dirty.value = false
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
    }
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
    error.value = e instanceof ApiError ? e.message : '分析失败，请检查来源和连接后重试。'
    if (e instanceof ApiError && e.taskId) taskId.value = e.taskId
  } finally {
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
      mode.value = 'live'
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
      product.value = blankProduct()
      hypotheses.value = [
        { id: 'zhihu-claim', text: pending.claim },
        { id: 'additional-1', text: '' },
        { id: 'additional-2', text: '' },
      ]
      selected.value = 'zhihu-claim'
      mobileTab.value = 'product'
      pendingZhihu.value = null
    } else error.value = '本次知乎来源未保留。请返回“知乎观点入口”重新选择；未自动恢复其他观点。'
  }
  void checkConnection()
})
</script>

<template>
  <!-- THESIS: Real research moves from a source to a checkable judgment, behind login.
  OWN-WORLD: Midnight blue task canvas, quiet silver rules, readable evidence surfaces.
  STORY: Define a product and claims, bring real comments, inspect AI findings and next steps.
  FIRST VIEWPORT: Project heading over two unequal work areas; research setup left, source editor right.
  FORM: User-pinned dark research console; no invented chart, metric, sample or result.
  FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md -->
  <div class="workspace-page research-console">
    <div class="project-breadcrumb">
      <NuxtLink to="/">研究总览</NuxtLink><span>/</span
      ><span>{{ product.name || '新建研究' }}</span>
    </div>
    <div class="page-title-row">
      <div>
        <h1>让每一个卖点，都有据可依。</h1>
        <p>从真实原话出发，找到海外市场的支持、分歧与下一步。</p>
      </div>
      <button class="button secondary small" :disabled="busy" @click="reset">
        <Plus :size="16" />新建研究
      </button>
    </div>
    <div class="research-status-row">
      <span
        ><span
          class="connection-dot"
          :class="{ connected: health?.model_configured && health?.model_authorized }"
        ></span
        >{{
          health?.model_configured && health?.model_authorized
            ? `AI 已连接 · ${health.model_name}`
            : connectionError || (health ? 'AI 尚未就绪' : '正在检查 AI 连接')
        }}</span
      >
      <span>{{ marketplace === 'US' ? '美国站 · US' : '德国站 · DE' }}</span>
      <span>{{
        collectionSummary ? `${collectionSummary.usable} 条有效评论` : '等待导入评论'
      }}</span>
      <a
        v-if="health?.preview_ai_available && health.preview_task_id"
        :href="`/workspace?task=${health.preview_task_id}`"
        >回看已完成的 AI 研究 <ArrowRight :size="14"
      /></a>
    </div>
    <ZhihuContextPanel v-if="zhihuContext" :context="zhihuContext" />
    <section v-if="needsReviewRecovery" class="review-recovery">
      <h2>商品资料已保留，补上评论就能继续</h2>
      <p>
        {{
          collectionSummary?.review_access === 'login_required'
            ? 'Amazon 要求登录后查看评论，本次未取得正文。'
            : '本次未取得可用评论。'
        }}
      </p>
      <div class="button-row">
        <a
          v-if="amazonReviewsUrl"
          :href="amazonReviewsUrl"
          target="_blank"
          rel="noopener"
          class="text-link"
          >打开原评论页</a
        ><button class="button primary" @click="recoverReviews">保留商品，改用浏览器评论</button>
      </div>
    </section>
    <div class="mobile-tabs" role="tablist" aria-label="工作台区域">
      <button
        v-for="tab in [
          { id: 'product', label: '产品与假设' },
          { id: 'evidence', label: '评论与证据' },
          { id: 'action', label: '验证计划' },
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
    <div class="workbench">
      <section
        class="work-panel product-panel"
        :class="{ 'mobile-visible': mobileTab === 'product' }"
      >
        <div class="panel-heading">
          <h2><SlidersHorizontal :size="16" />产品与假设</h2>
          <span class="panel-hint">研究设置</span>
        </div>
        <div class="product-content">
          <fieldset :disabled="busy || !hydrated">
            <legend class="sr-only">产品资料与卖点假设</legend>
            <AmazonSourceForm
              v-model="amazonInput"
              v-model:marketplace="marketplace"
              v-model:limit="reviewLimit"
              v-model:source-mode="sourceMode"
              :health="health"
              :error="connectionError"
              @check="checkConnection"
            />
            <label class="field-label" for="target-market">目标市场 *</label
            ><input
              id="target-market"
              v-model="product.market"
              placeholder="填写计划进入的市场与用户群体"
              maxlength="200"
            />
            <div class="section-line hypothesis-heading">
              <h3>待验证卖点</h3>
              <span>{{ hypotheses.length }} / 5</span>
            </div>
            <p class="field-hint">写下 3–5 条你希望用评论检验的具体主张。</p>
            <div class="hypothesis-list">
              <div
                v-for="(h, index) in hypotheses"
                :key="h.id"
                class="hypothesis-card"
                :class="{ selected: selected === h.id }"
              >
                <div class="hypothesis-card-top">
                  <button
                    class="hypothesis-select"
                    :aria-label="`选择卖点 ${index + 1}`"
                    @click="selectHypothesis(h.id)"
                  >
                    <span>{{ String(index + 1).padStart(2, '0') }}</span><span>卖点假设</span
                    ><ArrowRight v-if="selected === h.id" :size="14" /></button
                  ><button
                    class="icon-button delete-hypothesis"
                    :aria-label="`删除卖点 ${index + 1}`"
                    :disabled="hypotheses.length <= 3"
                    @click="remove(h.id)"
                  >
                    <Trash2 :size="14" />
                  </button>
                </div>
                <input
                  v-model="h.text"
                  :aria-label="`卖点 ${index + 1} 内容`"
                  maxlength="100"
                  placeholder="输入你的卖点假设"
                  @focus="selected = h.id"
                />
                <EvidenceStatus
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
            v-if="sourceMode === 'import'"
            class="button primary full-width"
            :disabled="busy || !hydrated"
            @click="openImportEditor"
          >
            {{ current ? '重新导入评论' : '进入评论编辑区' }}<ArrowRight :size="16" />
          </button>
          <button
            v-else
            class="button primary full-width"
            :disabled="busy || !hydrated"
            @click="startAnalysis"
          >
            <LoaderCircle v-if="busy" :size="16" class="spin" />{{
              busy ? '正在采集与分析…' : '开始真实分析'
            }}
          </button>
        </div>
        <div class="research-boundary">
          <NuxtLink to="/zhihu" class="text-link"
            >从知乎观点开始 <ArrowRight :size="14"
          /></NuxtLink>
        </div>
      </section>
      <section
        class="work-panel evidence-panel"
        :class="{ 'mobile-visible': mobileTab === 'evidence' }"
      >
        <div class="panel-heading">
          <h2><Search :size="16" />{{ editingImport ? '真实评论导入' : '证据与判断' }}</h2>
          <span class="panel-hint">{{ current ? '原文与结论相邻' : '准备研究素材' }}</span>
        </div>
        <div v-if="busy" class="state-block loading-state" role="status">
          <LoaderCircle :size="30" class="spin" />
          <h3>{{ realStage }}</h3>
          <p>任务正在处理，请勿重复提交。</p>
          <p v-if="taskId" class="task-id">任务：{{ taskId }}</p>
        </div>
        <div v-else-if="editingImport" id="review-import-editor" class="import-canvas">
          <div class="source-editor-intro">
            <h3>把原话带进来，让判断有出处。</h3>
            <p>粘贴评论，或读取你已保存的 Amazon 评论页。核对来源后再提交分析。</p>
          </div>
          <p v-if="error" class="import-submit-error" role="alert">{{ error }}</p>
          <p v-if="error && taskId" class="task-id">任务：{{ taskId }}。重新提交前请先核对状态。</p>
          <ReviewImportForm
            v-model="importDraft"
            :asin="amazonInput"
            :marketplace="marketplace"
            :max-reviews="health?.max_reviews || 2"
            @ready="preparedImport = $event"
          />
          <div class="import-submit-actions">
            <button
              class="button primary"
              :disabled="!preparedImport || !hydrated"
              @click="startAnalysis"
            >
              分析已导入评论 <Sparkles :size="16" /></button
            ><button class="text-button" @click="reviewProductDetails">核对商品与卖点</button>
          </div>
          <p class="field-hint">提交后调用已配置的 AI 模型。读取与预览不会发起分析。</p>
        </div>
        <div v-else-if="error" class="state-block error-state" role="alert">
          <AlertCircle :size="30" />
          <h3>当前无法生成分析</h3>
          <p>{{ error }}</p>
          <p v-if="taskId" class="task-id">任务：{{ taskId }}</p>
          <NuxtLink to="/projects" class="text-link">查看历史项目</NuxtLink>
        </div>
        <div v-else-if="!current" class="state-block evidence-welcome">
          <QuoteIcon :size="30" />
          <h3>{{ dirty ? '资料已修改，请重新分析' : '等待你的第一批评论' }}</h3>
          <p>填写商品与卖点，提交评论后，AI 将整理支持、反对和证据缺口。</p>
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
                  : 'AI 立场判断 · 样本汇总'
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
            <span class="help-text">单商品样本</span>
          </div>
          <div v-if="current.evidence.length" class="evidence-filter">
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
          <div class="evidence-cards" :class="{ 'side-by-side': current.status === 'conflict' }">
            <EvidenceCard
              v-for="(ev, index) in visibleEvidence"
              :key="ev.id"
              :evidence="ev"
              :index="index + 1"
              :focused="focusedEvidence === ev.id"
            />
          </div>
          <p v-if="!visibleEvidence.length" class="no-related">
            本批次没有该分类的评论。可切换其他分类，或补充来源。
          </p>
          <div class="analysis-explanation">
            <h3>为什么这样判断？</h3>
            <p>{{ current.explanation }}</p>
          </div>
          <div class="gap-panel">
            <h3><Info :size="16" />结论的边界：还缺少什么？</h3>
            <ul>
              <li v-for="gap in current.gaps" :key="gap">{{ gap }}</li>
            </ul>
          </div>
        </div>
        <div v-if="storageMessage" class="storage-note" role="status">
          <Check :size="14" />{{ storageMessage }}
        </div>
      </section>
      <section
        v-if="(current && !busy) || mobileTab === 'action'"
        class="work-panel action-panel"
        :class="{ 'mobile-visible': mobileTab === 'action' }"
      >
        <div class="panel-heading">
          <h2><FlaskConical :size="16" />下一步验证计划</h2>
        </div>
        <ValidationPanel v-if="current && !busy" :key="current.hypothesisId" :result="current" />
        <div v-else class="state-block">
          <h3>分析后生成验证计划</h3>
          <p>访谈问题、待测试文案和行动清单会随分析结果一起出现。</p>
        </div>
      </section>
    </div>
    <ZhihuDiscussionDraft
      v-if="zhihuContext && results.length && !busy"
      :context="zhihuContext"
      :hypotheses="hypotheses"
      :results="results"
      :product="product.name"
    />
    <p v-if="results.length" class="workspace-bottom">
      <Info :size="13" />单商品小样本不代表市场整体偏好。请结合原文与样本范围判断。
    </p>
  </div>
</template>
