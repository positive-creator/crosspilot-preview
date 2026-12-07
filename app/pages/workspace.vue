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
  fetchCollectionBudget,
  fetchReadyProducts,
  searchZhihuSnapshot,
  type ReadyProduct,
  fetchAnalysisTask,
  outlineViewpoints,
  searchAmazon,
  type AmazonSearchResult,
} from '~/services/api'
import type { ApiHealth, ApiResult, ReviewImportPayload } from '~/types/api'
import { emptyReviewImport } from '~/services/reviewImport'
import type { ZhihuContext } from '~/types/zhihu'
import { checkedContext, checkedSources, sourceKey, sourceLabels } from '~/services/zhihu'
import { readResearchDraft, saveResearchDraft } from '~/services/researchDraft'
const route = useRoute()
const judgeMode = computed(() => route.query.judge === '1')
const readyProducts = ref<ReadyProduct[]>([])
const selectedReady = computed(() =>
  readyProducts.value.find(
    (p) => p.asin === amazonInput.value.trim().toUpperCase() || p.url === amazonInput.value.trim(),
  ),
)
const auth = useBrowserAuth()
const zhihuContext = ref<ZhihuContext | null>(null)
const zhihuContexts = ref<ZhihuContext[]>([])
const activeSources = computed(() => {
  const keys = selectedHypothesis.value?.sourceKeys
  return keys?.length
    ? zhihuContexts.value.filter((v) => keys.includes(sourceKey(v)))
    : zhihuContexts.value
})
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
const sourceMode = ref<'collect' | 'import'>('collect')
const importDraft = ref(emptyReviewImport())
const preparedImport = ref<ReviewImportPayload | null>(null)
watch(sourceMode, () => {
  preparedImport.value = null
})
const health = ref<ApiHealth | null>(null)
const connectionError = ref('')
const collectionBudget = ref<{ remaining_local_budget: number; monthly_limit: number } | null>(null)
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
// Amazon gates review text behind a sign-in on some storefronts. When the same ASIN
// was read on a sister storefront instead, say so plainly rather than implying a
// direct read of the requested marketplace.
const sisterStorefrontNote = computed(() => {
  const domain = collectionSummary.value?.review_source_domain
  if (!domain || !collectionSummary.value?.usable) return ''
  return `本批评论来自 ${domain}，仅作探索线索，不作为目标站点的偏好结论。`
})
const contextExpanded = ref(false)
const amazonReviewsUrl = computed(() => {
  const asin =
    realData.value?.product.asin || archivedProject.value?.sourceAsin || amazonInput.value.trim()
  return /^[A-Z0-9]{10}$/.test(asin)
    ? `https://${collectionSummary.value?.review_source_domain?.split(', ')[0] || (marketplace.value === 'DE' ? 'www.amazon.de' : 'www.amazon.com')}/product-reviews/${asin}`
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
  market: '美国市场',
  category: '',
  channel: '',
})
const blankHypotheses = (): Hypothesis[] => [1].map((n) => ({ id: `claim-${n}`, text: '' }))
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
const flowStep = ref(1)
const searchQuery = ref('')
const researchTitle = ref('新的观点研究')
const draftStatus = ref('')
const draftReady = ref(false)
const advancedSource = ref(false)
const outlining = ref(false)
const amazonKeyword = ref('')
const findingProducts = ref(false)
const productSearch = ref<AmazonSearchResult | null>(null)
const productSearchError = ref('')
async function findProducts() {
  if (findingProducts.value || !amazonKeyword.value.trim()) return
  findingProducts.value = true
  productSearchError.value = ''
  productSearch.value = null
  try {
    productSearch.value = await searchAmazon(amazonKeyword.value.trim(), marketplace.value)
  } catch (e) {
    productSearchError.value = e instanceof Error ? e.message : '找商品失败，请稍后重试。'
  } finally {
    findingProducts.value = false
    void auth.refresh()
  }
}
function pickProduct(item: AmazonSearchResult['products'][number]) {
  amazonInput.value = item.asin
  product.value.name = item.title || item.asin
}
watch(marketplace, () => {
  productSearch.value = null
})

const outcomeTab = ref<'evidence' | 'plan' | 'discussion'>('evidence')
let mounted = true
let draftTimer: ReturnType<typeof setTimeout> | undefined
function resizeQuestionInputs() {
  if (!import.meta.client) return
  document
    .querySelectorAll<HTMLTextAreaElement>('.flow-question-panel textarea')
    .forEach((field) => {
      field.style.height = 'auto'
      field.style.height = `${field.scrollHeight + 2}px`
    })
}
watch(
  [hypotheses, flowStep, hydrated],
  async () => {
    await nextTick()
    resizeQuestionInputs()
  },
  { deep: true, flush: 'post' },
)

const current = computed(() => results.value.find((r) => r.hypothesisId === selected.value))
const editingImport = computed(
  () => mode.value === 'live' && sourceMode.value === 'import' && !current.value && !busy.value,
)
async function openImportEditor() {
  sourceMode.value = 'import'
  if (!importDraft.value.productTitle && product.value.name)
    importDraft.value.productTitle = product.value.name
  if (results.value.length) {
    results.value = []
    realData.value = null
    archivedProject.value = null
    savedLocally.value = false
    dirty.value = true
    taskId.value = ''
  }
  flowStep.value = 3
  mobileTab.value = 'evidence'
  await nextTick()
  document.getElementById('review-import-editor')?.scrollIntoView({ block: 'start' })
}
function reviewProductDetails() {
  flowStep.value = 2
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
const conciseFocus = computed(() => {
  const h = selectedHypothesis.value || hypotheses.value[0]
  return h?.text || h?.summary || '待确认验证问题'
})
async function checkConnection() {
  connectionError.value = ''
  health.value = null
  try {
    const [connection, budget, ready] = await Promise.all([
      fetchHealth(),
      fetchCollectionBudget(),
      fetchReadyProducts(),
    ])
    health.value = connection
    collectionBudget.value = budget
    readyProducts.value = ready.products
  } catch (e) {
    connectionError.value = e instanceof ApiError ? e.message : '后端连接失败。'
  }
}
watch(flowStep, async () => {
  if (import.meta.client) {
    await nextTick()
    window.scrollTo(0, 0)
  }
})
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
      taskId.value = ''
    }
    if (draftReady.value && !busy.value) taskId.value = ''
    error.value = ''
  },
  { deep: true },
)
async function reset() {
  persistDraft()
  researchTitle.value = '新的观点研究'
  searchQuery.value = ''
  flowStep.value = 1
  outcomeTab.value = 'evidence'
  advancedSource.value = false
  productSearch.value = null
  productSearchError.value = ''
  amazonKeyword.value = ''
  zhihuContext.value = null
  zhihuContexts.value = []
  sourceMode.value = 'collect'
  importDraft.value = emptyReviewImport()
  preparedImport.value = null
  productOpen.value = true
  product.value = blankProduct()
  hypotheses.value = blankHypotheses()
  results.value = []
  selected.value = 'claim-1'
  error.value = ''
  dirty.value = false
  projectId.value = crypto.randomUUID()
  projectCreatedAt.value = new Date().toISOString()
  storageMessage.value = ''
  savedLocally.value = false
  realData.value = null
  taskId.value = ''
  amazonInput.value = ''
  archivedProject.value = null
  mobileTab.value = 'product'
  await nextTick()
  persistDraft()
  if (draftStatus.value === '草稿已保存')
    await navigateTo({ path: '/workspace', query: { draft: projectId.value } })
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
  outcomeTab.value = 'evidence'
  mobileTab.value = 'evidence'
}
function startAnalysis() {
  flowStep.value = 3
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
      hypotheses.value.length < 1 ||
      hypotheses.value.some((h) => !h.text.trim()))
  ) {
    error.value = '请填写 Amazon ASIN 或商品链接、目标市场及 1–5 个非空验证问题。'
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
          zhihu_contexts: snapshotDto(zhihuContexts.value),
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
    flowStep.value = 4
    outcomeTab.value = 'evidence'
    productOpen.value = false
    projectId.value = projectId.value || crypto.randomUUID()
    projectCreatedAt.value = projectCreatedAt.value || new Date().toISOString()
    const project: Project = {
      zhihuContext: runMode === 'live' ? snapshotDto(zhihuContext.value) : null,
      zhihuContexts: snapshotDto(zhihuContexts.value),
      id: projectId.value,
      name: researchTitle.value,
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
    preparedImport.value = null
    busy.value = false
    if (auth.session.value.authenticated) void auth.refresh()
  }
}
function selectSources(contexts: ZhihuContext[]) {
  zhihuContexts.value = checkedSources(contexts)
  zhihuContext.value = zhihuContexts.value[0] || null
  taskId.value = ''
  // A different background invalidates the old analysis association.
  if (results.value.length) {
    results.value = []
    realData.value = null
    archivedProject.value = null
    taskId.value = ''
  }
}
const overviewCache = useViewpointOutlines()
async function chooseSource(contexts: ZhihuContext[]) {
  if (outlining.value) return
  selectSources(contexts)
  if (!zhihuContexts.value.length) return
  const old = hypotheses.value
  outlining.value = true
  busy.value = true
  error.value = ''
  let outlines: Awaited<ReturnType<typeof outlineViewpoints>>['items'] =
    zhihuContexts.value.flatMap((context) => {
      const outline = overviewCache.get(context)
      return outline ? [outline] : []
    })
  const missing = zhihuContexts.value.filter(
    (context) =>
      !overviewCache.get(context) &&
      !old.some(
        (h) => h.summary && h.viewpointDetails && h.sourceKeys?.includes(sourceKey(context)),
      ),
  )
  try {
    if (missing.length)
      outlines = [
        ...outlines,
        ...(
          await outlineViewpoints(missing.map((context) => ({ key: sourceKey(context), context })))
        ).items,
      ]
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'AI观点整理暂未完成，可自行填写简短观点和问题。'
  } finally {
    outlining.value = false
    busy.value = false
    void auth.refresh()
  }
  if (!mounted) return
  hypotheses.value = zhihuContexts.value.map((context) => {
    const key = sourceKey(context)
    const existing = old.find((h) => h.sourceKeys?.includes(key))
    const outline = outlines.find((v) => v.key === key)
    return existing?.summary && existing.viewpointDetails
      ? existing
      : {
          ...existing,
          id: key,
          sourceKeys: [key],
          summary: outline?.summary || existing?.summary || '',
          viewpointDetails: outline
            ? {
                points: outline.points || [],
                conditions: outline.conditions || '',
                caveats: outline.caveats || '',
              }
            : existing?.viewpointDetails,
          text:
            existing?.text && !existing.text.startsWith('这段经验在目标市场')
              ? existing.text
              : outline?.question || '',
          searchKeyword: outline?.search_keyword || '',
        }
  })
  selected.value = hypotheses.value[0]!.id
  amazonKeyword.value = hypotheses.value[0]!.searchKeyword || ''
  researchTitle.value = searchQuery.value
    ? `${searchQuery.value} · 观点验证`
    : zhihuContexts.value[0]!.title.slice(0, 36)
  results.value = []
  realData.value = null
  taskId.value = ''
  flowStep.value = 2
}
function sourcesFor(h: Hypothesis) {
  return zhihuContexts.value
    .map((source, index) => ({ source, index }))
    .filter((v) => h.sourceKeys?.includes(sourceKey(v.source)))
}
function ownIdea() {
  zhihuContext.value = null
  zhihuContexts.value = []
  hypotheses.value = blankHypotheses()
  selected.value = 'claim-1'
  results.value = []
  realData.value = null
  taskId.value = ''
  flowStep.value = 2
}
function moveStep(step: number) {
  if (busy.value) return
  error.value = ''
  if (step === 2 && flowStep.value === 1 && zhihuContexts.value.length) {
    chooseSource(zhihuContexts.value)
    return
  }
  if (step >= 2 && flowStep.value === 1 && !zhihuContexts.value.length) {
    error.value = '先勾选观点，或选择已有想法直接验证。'
    return
  }
  if (step >= 3 && (!product.value.market.trim() || hypotheses.value.some((h) => !h.text.trim()))) {
    flowStep.value = 2
    error.value = '先确认验证问题和目标市场。'
    return
  }
  if (step === 4 && !results.value.length) {
    error.value = '完成评论分析后，就能在这里查看结果。'
    return
  }
  flowStep.value = step
}
function persistDraft() {
  if (!draftReady.value || !projectId.value) return
  try {
    saveResearchDraft(
      snapshotDto({
        id: projectId.value,
        title: researchTitle.value,
        step: flowStep.value,
        query: searchQuery.value,
        context: zhihuContext.value,
        contexts: zhihuContexts.value,
        product: product.value,
        hypotheses: hypotheses.value,
        asin: amazonInput.value,
        marketplace: marketplace.value,
        sourceMode: sourceMode.value,
        reviews: importDraft.value,
        taskId: taskId.value,
        updatedAt: new Date().toISOString(),
      }),
    )
    draftStatus.value = '草稿已保存'
  } catch {
    draftStatus.value = '本机保存失败，请保留当前资料'
  }
}
watch(
  [
    researchTitle,
    flowStep,
    searchQuery,
    zhihuContext,
    zhihuContexts,
    product,
    hypotheses,
    amazonInput,
    marketplace,
    sourceMode,
    importDraft,
    taskId,
  ],
  () => {
    if (!draftReady.value) return
    clearTimeout(draftTimer)
    draftTimer = setTimeout(persistDraft, 200)
  },
  { deep: true, flush: 'post' },
)
onBeforeUnmount(() => {
  window.removeEventListener('pagehide', persistDraft)
  window.removeEventListener('resize', resizeQuestionInputs)
  mounted = false
  clearTimeout(draftTimer)
  persistDraft()
})
onMounted(async () => {
  window.addEventListener('pagehide', persistDraft)
  window.addEventListener('resize', resizeQuestionInputs)
  try {
    if (
      !route.query.task &&
      !route.query.project &&
      !route.query.new &&
      (!judgeMode.value || route.query.draft)
    ) {
      const draft = readResearchDraft(
        typeof route.query.draft === 'string' ? route.query.draft : undefined,
      )
      if (draft) {
        projectId.value = draft.id
        researchTitle.value = draft.title
        flowStep.value = draft.step
        searchQuery.value = draft.query
        zhihuContext.value = draft.context
        zhihuContexts.value = checkedSources(draft.contexts, draft.context)
        product.value = draft.product
        hypotheses.value = draft.hypotheses
        selected.value = draft.hypotheses[0]!.id
        amazonInput.value = draft.asin
        marketplace.value = draft.marketplace
        sourceMode.value =
          draft.sourceMode === 'import' && draft.reviews.reviews.some((r) => r.text.trim())
            ? 'import'
            : 'collect'
        importDraft.value = draft.reviews
        taskId.value = draft.taskId
      }
    }
  } catch {
    draftStatus.value = '草稿暂时无法读取；当前输入不会覆盖原记录'
  }
  if (judgeMode.value && !route.query.draft && !route.query.task) {
    try {
      const ready = await fetchReadyProducts()
      if (!mounted) return
      readyProducts.value = ready.products
      const item = ready.products[0]
      if (item) {
        const snapshot = await searchZhihuSnapshot('旅行收纳包')
        if (!mounted) return
        const context = checkedContext(snapshot.items[0])
        zhihuContexts.value = context ? [context] : []
        zhihuContext.value = context
        hypotheses.value = [
          {
            id: 'judge-capacity',
            summary: '短途出行中，收纳容量与便携性可能存在取舍。',
            text: '容量更大是否更适合短途出行？',
            sourceKeys: context ? [sourceKey(context)] : [],
            searchKeyword: 'travel organizer bag',
          },
        ]
        selected.value = 'judge-capacity'
        amazonInput.value = item.asin
        marketplace.value = item.marketplace
        product.value.name = item.title
        researchTitle.value = '评委快速验证'
        searchQuery.value = '旅行收纳包'
        flowStep.value = 2
      } else error.value = '已存真实资料暂不可用，可回看已完成的研究，或自行选择商品。'
    } catch {
      error.value = '暂时无法载入快速验证资料，请稍后重试。'
    }
  }
  const restoredStep = flowStep.value
  const requestedTask = typeof route.query.task === 'string' ? route.query.task : taskId.value
  if (requestedTask) {
    mode.value = 'live'
    await nextTick()
    try {
      let task = await fetchAnalysisTask(requestedTask)
      const deadline = Date.now() + 11 * 60 * 1000
      while (mounted && ['queued', 'running'].includes(task.status) && Date.now() < deadline) {
        busy.value = true
        flowStep.value = 3
        realStage.value = task.stage
        await new Promise((resolve) => setTimeout(resolve, 1200))
        task = await fetchAnalysisTask(requestedTask)
      }
      if (!mounted) return
      busy.value = false
      if (task.status !== 'complete' || !task.result || !task.request)
        throw new Error('任务尚未完成，可稍后继续查看。')
      const data = task.result
      zhihuContext.value = checkedContext(task.request.zhihu_context)
      zhihuContexts.value = checkedSources(task.request.zhihu_contexts, zhihuContext.value)
      product.value = {
        ...product.value,
        name: data.product.title || data.product.asin,
        description: data.product.description || '',
        market: task.request.target_market,
      }
      hypotheses.value = task.request.hypotheses.map((h) => ({
        ...h,
        sourceKeys: h.source_keys || [],
        summary: h.viewpoint_summary || undefined,
        viewpointDetails: h.viewpoint_details || undefined,
        searchKeyword: h.search_keyword || undefined,
      }))
      amazonInput.value = data.product.asin
      marketplace.value = data.product.marketplace
      reviewLimit.value = task.request.max_reviews
      await nextTick()
      realData.value = data
      results.value = adaptResults(data)
      selected.value = hypotheses.value[0]?.id || ''
      taskId.value = task.id
      flowStep.value = restoredStep === 2 ? 2 : 4
      projectId.value = projectId.value || task.id
      projectCreatedAt.value = task.created_at
      if (researchTitle.value === '新的观点研究')
        researchTitle.value = `${product.value.name.slice(0, 30)} · 观点验证`
      const project: Project = {
        zhihuContext: snapshotDto(zhihuContext.value),
        zhihuContexts: snapshotDto(zhihuContexts.value),
        id: projectId.value,
        name: researchTitle.value,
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
      } catch {
        storageMessage.value = '结果已载入，本机历史保存失败。'
      }
    } catch (e) {
      busy.value = false
      flowStep.value = 3
      error.value = e instanceof Error ? e.message : '暂时无法读取结果。'
    }
  } else if (route.query.project) {
    try {
      const p = readProjects().find((p) => p.id === route.query.project)
      if (!p) {
        error.value = '未找到这个本地项目，请前往历史项目重新选择。'
        return
      }
      flowStep.value = 4
      researchTitle.value = p.name
      product.value = p.product
      hypotheses.value = p.hypotheses
      zhihuContext.value = checkedContext(p.zhihuContext)
      zhihuContexts.value = checkedSources(p.zhihuContexts, zhihuContext.value)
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
      zhihuContexts.value = checkedSources([], zhihuContext.value)
      sourceMode.value = 'collect'
      amazonInput.value = ''
      importDraft.value = emptyReviewImport()
      product.value = blankProduct()
      hypotheses.value = [{ id: 'zhihu-claim', text: pending.claim }]
      selected.value = 'zhihu-claim'
      flowStep.value = 2
      mobileTab.value = 'product'
      pendingZhihu.value = null
    } else error.value = '本次知乎来源未保留。请返回“知乎观点入口”重新选择；未自动恢复其他观点。'
  }
  if (!mounted) return
  if (route.query.step === '1') flowStep.value = 1
  projectId.value = projectId.value || crypto.randomUUID()
  projectCreatedAt.value = projectCreatedAt.value || new Date().toISOString()
  draftReady.value = true
  persistDraft()
  if (
    draftStatus.value === '草稿已保存' &&
    (route.query.new ||
      route.query.step ||
      route.query.from ||
      route.query.task ||
      route.query.project ||
      (judgeMode.value && !route.query.draft))
  )
    await navigateTo(
      {
        path: '/workspace',
        query: { draft: projectId.value, ...(judgeMode.value ? { judge: '1' } : {}) },
      },
      { replace: true },
    )
  amazonKeyword.value = hypotheses.value.find((h) => h.searchKeyword)?.searchKeyword || ''
  hydrated.value = true
  void checkConnection()
})
</script>

<template>
  <!-- THESIS: One research, from a Chinese viewpoint to checkable overseas evidence and a discussion.
  OWN-WORLD: Midnight canvas, silver-blue actions, sparse writing, source and question kept together.
  STORY: Choose a source, confirm one question, bring real reviews, take a grounded draft back to discussion.
  FIRST VIEWPORT: One project name, four quiet steps, one primary action per stage.
  FORM: User-approved four-stage research flow; progressive disclosure within the existing mountain-ocean identity.
  FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md -->
  <div class="workspace-page research-console research-flow">
    <header class="flow-heading">
      <div>
        <h1>{{ researchTitle }}</h1>
        <span class="flow-save" role="status">{{ draftStatus }}</span>
      </div>
      <button class="text-button" :disabled="busy || !hydrated" @click="reset">
        <Plus :size="15" />新建研究
      </button>
    </header>
    <div v-if="judgeMode" class="judge-quick-bar">
      <div>
        <strong>免填商品与评论，直接验证</strong>
        <p>使用已存真实评论；确认问题后可调用真实 AI。</p>
      </div>
      <NuxtLink v-if="health?.preview_task_id" :to="`/workspace?task=${health.preview_task_id}`"
        >回看已完成研究 ↗</NuxtLink
      >
    </div>
    <nav class="flow-steps" aria-label="研究进度">
      <button
        v-for="(label, index) in ['找观点', '确认问题', '对照证据', '形成讨论']"
        :key="label"
        :aria-current="flowStep === index + 1 ? 'step' : undefined"
        :class="{ active: flowStep === index + 1, complete: flowStep > index + 1 }"
        :disabled="busy || !hydrated"
        @click="moveStep(index + 1)"
      >
        <span>{{ index + 1 }}</span>{{ label }}<Check v-if="flowStep > index + 1" :size="13" />
      </button>
    </nav>
    <p v-if="error && !busy" class="flow-error" role="alert">{{ error }}</p>
    <section v-if="flowStep === 1" class="flow-discovery">
      <div class="flow-stage-title">
        <div>
          <h2>从一条观点开始。</h2>
          <p>找到你想带到海外验证的想法。</p>
        </div>
        <button class="text-button" :disabled="!hydrated" @click="ownIdea">
          已有想法，直接验证 <ArrowRight :size="15" />
        </button>
      </div>
      <p v-if="!hydrated" class="flow-muted" role="status">正在恢复研究…</p>
      <ZhihuWorkbench
        v-if="hydrated"
        :key="projectId"
        embedded
        :initial-query="searchQuery"
        :initial-sources="zhihuContexts"
        :preparing="outlining"
        @selection="selectSources"
        @query="searchQuery = $event"
        @choose="chooseSource"
      />
    </section>
    <div v-else class="flow-study">
      <aside
        class="flow-context"
        :class="{
          'context-expanded': contextExpanded,
          'context-collapsible': flowStep !== 3 || judgeMode,
        }"
      >
        <h2>{{ flowStep === 2 ? `已选观点 · ${zhihuContexts.length}` : '这次研究' }}</h2>
        <button
          v-if="flowStep !== 3 || judgeMode"
          class="flow-context-toggle text-button"
          :aria-expanded="contextExpanded"
          @click="contextExpanded = !contextExpanded"
        >
          {{ contextExpanded ? '收起详情' : '来源与详情' }}
        </button>
        <template v-if="flowStep !== 2">
          <p class="flow-current-question">{{ conciseFocus }}</p>
          <span class="flow-market">{{ product.market || '待确认目标市场' }}</span>
        </template>
        <div v-if="flowStep === 2 && zhihuContexts.length" class="flow-original-list">
          <article v-for="(source, index) in zhihuContexts" :key="sourceKey(source)">
            <h3>观点 {{ index + 1 }}</h3>
            <p class="flow-viewpoint-summary">{{ source.title }}</p>
            <details class="flow-source-details">
              <summary>查看原文摘录</summary>
              <blockquote class="flow-original">{{ source.excerpt }}</blockquote>
            </details>
            <small class="flow-muted"
              >{{ sourceLabels[source.origin] }} · {{ source.author || '作者未记录' }}</small
            >
            <a
              class="flow-source-link"
              :href="source.source_url"
              target="_blank"
              rel="noopener noreferrer"
              >核对原文 ↗</a
            >
          </article>
        </div>
        <details v-else-if="zhihuContexts.length" class="flow-source-details">
          <summary>关联观点 · {{ activeSources.length }} 条</summary>
          <article v-for="source in activeSources" :key="sourceKey(source)">
            <blockquote>{{ source.excerpt }}</blockquote>
            <a :href="source.source_url" target="_blank" rel="noopener noreferrer">核对原文 ↗</a>
          </article>
          <small>作为问题背景，不计入评论支持率。</small>
        </details>
        <p v-else class="flow-muted">观点来源：自行提出</p>
        <button v-if="flowStep > 2" class="text-button" :disabled="busy" @click="moveStep(2)">
          修改验证问题
        </button>
        <div v-if="flowStep === 3" class="flow-product-source">
          <h3>{{ judgeMode && selectedReady ? '研究额度' : '关联商品' }}</h3>
          <fieldset v-if="!judgeMode || !selectedReady" :disabled="busy || !hydrated">
            <legend class="sr-only">商品来源设置</legend>
            <template v-if="!advancedSource"
              ><label class="field-label" for="flow-asin">商品链接或 ASIN *</label
              ><input
                id="flow-asin"
                v-model="amazonInput"
                maxlength="500"
                placeholder="Amazon 商品链接或 ASIN"
              /><label class="field-label" for="flow-site">评论站点</label
              ><select id="flow-site" v-model="marketplace">
                <option value="US">美国站 · US</option>
                <option value="DE">德国站 · DE</option>
              </select></template
            >
            <details
              class="flow-source-options"
              @toggle="advancedSource = ($event.target as HTMLDetailsElement).open"
            >
              <summary>更多来源与连接设置</summary>
              <AmazonSourceForm
                v-if="advancedSource"
                v-model="amazonInput"
                v-model:marketplace="marketplace"
                v-model:limit="reviewLimit"
                v-model:source-mode="sourceMode"
                :health="health"
                :error="connectionError"
                @check="checkConnection"
              />
            </details>
          </fieldset>
          <span
            v-if="auth.session.value.role === 'demo' && sourceMode === 'collect' && !selectedReady"
            class="flow-quota"
            >今日自动获取 {{ auth.session.value.demo_collection_remaining ?? '—' }} /
            {{ auth.session.value.demo_collection_daily_limit ?? 3 }} 次</span
          >
          <span v-if="auth.session.value.role === 'demo'" class="flow-quota"
            >今日 AI {{ auth.session.value.demo_model_remaining }} /
            {{ auth.session.value.demo_model_daily_limit }} 次</span
          >
        </div>
        <div v-if="flowStep === 4 && hypotheses.length > 1" class="flow-claims">
          <h3>验证问题</h3>
          <button
            v-for="(h, index) in hypotheses"
            :key="h.id"
            :class="{ active: selected === h.id }"
            @click="selectHypothesis(h.id)"
          >
            <span>{{ index + 1 }}</span>{{ h.text }}
          </button>
        </div>
      </aside>
      <section v-if="flowStep === 2" class="flow-question-panel">
        <h2>确认要验证的问题。</h2>
        <button
          v-if="zhihuContexts.length && hypotheses.some((h) => !h.summary || !h.viewpointDetails)"
          class="text-button"
          :disabled="busy"
          @click="chooseSource(zhihuContexts)"
        >
          AI 完整概括已有观点
        </button>
        <p class="flow-muted">核对原意，再明确你想验证的对象。</p>
        <div v-if="sourcesFor(hypotheses[0]!).length" class="question-source-tags">
          <span v-for="v in sourcesFor(hypotheses[0]!)" :key="sourceKey(v.source)"
            >来自观点 {{ v.index + 1 }}</span
          >
        </div>
        <label class="field-label" for="flow-summary">观点概括</label
        ><textarea
          rows="5"
          id="flow-summary"
          class="viewpoint-summary-editor"
          v-model="hypotheses[0]!.summary"
          maxlength="1200"
          placeholder="完整概括核心观点、理由与取舍"
        />
        <ViewpointOverview :details="hypotheses[0]!.viewpointDetails" />
        <label class="field-label" for="flow-question">你想验证什么？</label
        ><textarea
          id="flow-question"
          v-model="hypotheses[0]!.text"
          rows="3"
          maxlength="200"
          placeholder="写下一句具体、可以用评论对照的问题"
        />
        <label class="field-label" for="target-market">目标市场与用户</label
        ><input
          id="target-market"
          v-model="product.market"
          maxlength="200"
          placeholder="例如：美国的短途商务出行用户"
        />
        <details class="flow-extra-questions" :open="hypotheses.length > 1">
          <summary>
            {{
              hypotheses.length > 1
                ? `其他验证问题 · ${hypotheses.length - 1}`
                : '添加其他验证问题（选填）'
            }}
          </summary>
          <div v-for="(h, index) in hypotheses.slice(1)" :key="h.id" class="flow-extra-question">
            <div class="flow-question-item">
              <span v-if="sourcesFor(h).length" class="flow-muted"
                >来自观点
                {{
                  sourcesFor(h)
                    .map((v) => v.index + 1)
                    .join('、')
                }}</span
              >
              <label class="field-label"
                >观点概括<textarea
                  rows="2"
                  v-model="h.summary"
                  class="viewpoint-summary-editor"
                  :aria-label="`观点概括 ${index + 2}`"
                  maxlength="1200"
                  placeholder="完整概括核心观点、理由与取舍"
                />
              </label>
              <ViewpointOverview :details="h.viewpointDetails" />
              <label class="field-label" :for="`flow-question-${index + 2}`">验证问题</label>
              <textarea
                :id="`flow-question-${index + 2}`"
                v-model="h.text"
                rows="3"
                :aria-label="`验证问题 ${index + 2}`"
                maxlength="200"
                placeholder="另一个想验证的问题"
              />
            </div>
            <button
              class="icon-button"
              :aria-label="`删除验证问题 ${index + 2}`"
              @click="remove(h.id)"
            >
              <Trash2 :size="15" />
            </button>
          </div>
          <button class="text-button" :disabled="hypotheses.length >= 5" @click="add">
            <Plus :size="14" />添加问题
          </button>
        </details>
        <details class="flow-rename">
          <summary>修改研究名称</summary>
          <input v-model="researchTitle" aria-label="研究名称" maxlength="100" />
        </details>
        <div class="flow-stage-actions">
          <button class="button primary" :disabled="!hydrated" @click="moveStep(3)">
            确认问题，找证据 <ArrowRight :size="16" /></button
          ><button class="text-button" @click="moveStep(1)">重新选观点</button>
        </div>
      </section>
      <section v-else-if="flowStep === 3" class="flow-review-panel">
        <div v-if="busy" class="state-block" role="status">
          <LoaderCircle :size="28" class="spin" />
          <h2>{{ realStage }}</h2>
          <p>请保留页面，任务正在处理。</p>
          <small v-if="taskId">任务 {{ taskId }}</small>
        </div>
        <template v-else>
          <div class="flow-stage-title">
            <div>
              <h2>用真实评论做对照。</h2>
              <p>核对商品和来源，再让 AI 整理证据。</p>
            </div>
            <span class="flow-connection">{{
              health?.model_configured && health?.model_authorized
                ? 'AI 已连接'
                : connectionError || 'AI 尚未就绪'
            }}</span>
          </div>
          <div class="evidence-source-tabs" role="group" aria-label="证据获取方式">
            <button :class="{ active: sourceMode === 'collect' }" @click="sourceMode = 'collect'">
              {{ selectedReady ? '使用已存真实评论' : '自动获取 Amazon 评论' }}
            </button>
            <button :class="{ active: sourceMode === 'import' }" @click="sourceMode = 'import'">
              补充已有评论
            </button>
          </div>
          <div v-if="needsReviewRecovery" class="flow-recovery">
            <p>本次没有取得评论正文，可以改用浏览器导入。</p>
            <button class="text-button" @click="recoverReviews">保留商品，导入评论</button
            ><a v-if="amazonReviewsUrl" :href="amazonReviewsUrl" target="_blank" rel="noopener"
              >打开评论页 ↗</a
            >
          </div>
          <div v-if="sourceMode === 'import'" id="review-import-editor">
            <ReviewImportForm
              v-model="importDraft"
              :asin="amazonInput"
              :marketplace="marketplace"
              :max-reviews="health?.max_reviews || 2"
              @ready="preparedImport = $event"
            />
            <div class="flow-stage-actions">
              <button
                class="button primary"
                :disabled="!preparedImport || !hydrated"
                @click="startAnalysis"
              >
                开始 AI 对照 <Sparkles :size="16" /></button
              ><span class="flow-muted">提交后计入 AI 使用次数</span>
            </div>
          </div>
          <div v-else class="flow-collect">
            <div v-if="readyProducts.length" class="ready-product-list">
              <h3>可直接验证的真实资料</h3>
              <button
                v-for="item in readyProducts"
                :key="item.asin + item.marketplace"
                :class="{ chosen: selectedReady?.asin === item.asin }"
                @click="pickProduct(item)"
              >
                <strong>{{ item.title }}</strong><span
                  >{{ item.review_count }} 条已存真实评论 ·
                  {{ item.retrieved_at.slice(0, 10) }}</span
                >
              </button>
              <p>保留原始来源与采集时间，不是本次重新抓取。</p>
            </div>
            <details class="other-product-search" :open="!judgeMode || !selectedReady">
              <summary>研究其他商品</summary>
              <form class="flow-product-search" @submit.prevent="findProducts">
                <label class="field-label" for="flow-amazon-search">找一款对照商品</label>
                <div>
                  <input
                    id="flow-amazon-search"
                    v-model="amazonKeyword"
                    maxlength="100"
                    placeholder="英文商品词，例如 sunscreen"
                  /><button
                    class="button secondary"
                    :disabled="findingProducts || !amazonKeyword.trim()"
                  >
                    {{ findingProducts ? '正在找商品…' : '搜索 Amazon' }}
                  </button>
                </div>
                <p class="flow-muted">选择同类商品，或在左侧粘贴商品链接。</p>
              </form>
            </details>
            <p v-if="productSearchError" role="alert" class="zhihu-error">
              {{ productSearchError }}
            </p>
            <div v-if="productSearch" class="flow-product-results">
              <p v-if="!productSearch.products.length" class="flow-muted">
                没有找到商品，可换个关键词或粘贴商品链接。
              </p>
              <button
                v-for="item in productSearch.products"
                :key="item.asin"
                :class="{ chosen: amazonInput === item.asin }"
                @click="pickProduct(item)"
              >
                <strong>{{ item.title || item.asin }}</strong><span
                  >{{ item.asin }} ·
                  {{ amazonInput === item.asin ? '已选择' : '选择这款商品' }}</span
                >
              </button>
            </div>
            <div v-if="amazonInput.trim() && !selectedReady" class="flow-selected-product">
              <span>本次对照</span><strong>{{ product.name || amazonInput }}</strong>
            </div>
            <div class="flow-stage-actions">
              <button
                class="button primary"
                :disabled="
                  !hydrated ||
                  !amazonInput.trim() ||
                  findingProducts ||
                  (!selectedReady &&
                    (!health?.collection_authorized || !health?.provider_configured)) ||
                  !health?.model_authorized ||
                  !health?.model_configured ||
                  (auth.session.value.role === 'demo' &&
                    auth.session.value.demo_model_remaining === 0)
                "
                @click="startAnalysis"
              >
                {{ selectedReady ? '用真实评论开始 AI 验证' : '自动获取并分析' }}
                <ArrowRight :size="15" />
              </button>
            </div>
            <p class="flow-muted">
              {{
                selectedReady
                  ? '本次直接使用已有真实评论，不需要登录 Amazon。'
                  : '先获取真实评论，再进行 AI 对照；受限时可补充已有评论。'
              }}
            </p>
            <p
              v-if="
                auth.session.value.role === 'demo' && auth.session.value.demo_model_remaining === 0
              "
              class="flow-muted"
            >
              今日 AI 次数已用完，可直接回看已完成的真实研究。
            </p>
            <NuxtLink
              v-if="health?.preview_task_id"
              class="text-button"
              :to="`/workspace?task=${health.preview_task_id}`"
              >查看已完成的真实研究 ↗</NuxtLink
            >
            <p v-if="collectionBudget && !selectedReady" class="flow-muted">
              自动获取记录预算 {{ collectionBudget.remaining_local_budget }} /
              {{ collectionBudget.monthly_limit }} · 相同商品优先使用缓存
            </p>
            <p
              v-if="
                health &&
                !selectedReady &&
                (!health.collection_authorized || !health.provider_configured)
              "
              class="zhihu-error"
              role="status"
            >
              自动获取服务尚未就绪，请检查服务端数据源配置。
            </p>
          </div>
          <p v-if="taskId" class="flow-muted">任务 {{ taskId }}；重新提交前请核对状态。</p>
        </template>
      </section>
      <section v-else class="flow-outcome-panel">
        <nav class="flow-outcome-tabs" aria-label="研究成果">
          <button
            v-for="tab in [
              { id: 'evidence', label: '证据与判断' },
              { id: 'plan', label: '验证计划' },
              { id: 'discussion', label: '讨论草稿' },
            ]"
            :key="tab.id"
            :class="{ active: outcomeTab === tab.id }"
            :aria-pressed="outcomeTab === tab.id"
            @click="outcomeTab = tab.id as typeof outcomeTab"
          >
            {{ tab.label }}
          </button>
        </nav>
        <template v-if="current">
          <template v-if="outcomeTab === 'evidence'">
            <div class="evidence-content">
              <div class="evidence-result-heading">
                <div class="section-line">
                  <span class="help-text">当前验证的假设</span
                  ><EvidenceStatus :status="current.status" />
                </div>
                <h2>{{ selectedHypothesis?.text }}</h2>
              </div>
              <div v-if="needsReviewRecovery" class="flow-recovery">
                <strong>自动获取暂未取得评论</strong>
                <p>
                  {{
                    collectionSummary?.review_access === 'login_required'
                      ? 'Amazon 返回了登录限制，本次未运行 AI 判断。'
                      : '本次没有可用评论，尚未运行 AI 判断。'
                  }}
                </p>
                <button class="text-button" @click="recoverReviews">保留商品，补充评论</button>
              </div>
              <p v-else-if="sisterStorefrontNote" class="help-text evidence-source-note">
                {{ sisterStorefrontNote }}
                <a v-if="amazonReviewsUrl" :href="amazonReviewsUrl" target="_blank" rel="noopener"
                  >打开原评论页 ↗</a
                >
              </p>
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
                    v-for="(ev, index) in current.evidence.filter(
                      (e) => e.judgment !== 'irrelevant',
                    )"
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
                    >{{
                      current.evidence.filter((e) => e.judgment === 'support').length
                    }}
                    支持</span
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
              <div
                class="evidence-cards"
                :class="{ 'side-by-side': current.status === 'conflict' }"
              >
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
              <details class="flow-explanation">
                <summary>为什么这样判断？</summary>
                <div class="analysis-explanation">
                  <p>{{ current.explanation }}</p>
                </div>
              </details>
              <div class="gap-panel">
                <h3><Info :size="16" />结论的边界：还缺少什么？</h3>
                <ul>
                  <li v-for="gap in current.gaps" :key="gap">{{ gap }}</li>
                </ul>
              </div>
            </div>

            <div class="flow-result-next">
              <button class="button primary" @click="outcomeTab = 'discussion'">
                整理讨论草稿 <ArrowRight :size="16" /></button
              ><button class="text-button" @click="openImportEditor">补充评论</button>
            </div>
          </template>
          <ValidationPanel
            v-else-if="outcomeTab === 'plan'"
            :key="current.hypothesisId"
            :result="current"
          />
          <ZhihuDiscussionDraft
            v-else
            :context="zhihuContext"
            :contexts="zhihuContexts"
            :hypotheses="hypotheses"
            :results="results"
            :product="product.name"
          />
        </template>
        <div v-else class="state-block">
          <h2>结果暂未就绪</h2>
          <button class="text-button" @click="moveStep(3)">回到评论对照</button>
        </div>
      </section>
    </div>
  </div>
</template>
