<script setup lang="ts">
import type { ReviewImportPayload } from '~/types/api'
import { emptyReview, prepareReviewImport, type ReviewImportDraft } from '~/services/reviewImport'
import { readAmazonReviewPage } from '~/services/reviewPageImport'

const props = defineProps<{
  modelValue: ReviewImportDraft
  asin: string
  marketplace: 'US' | 'DE'
  maxReviews: number
}>()
const emit = defineEmits<{
  'update:modelValue': [value: ReviewImportDraft]
  ready: [value: ReviewImportPayload | null]
}>()
const showPreview = ref(false)
const confirmed = ref(false)
const sameProduct = ref(false)
const attempted = ref(false)
const pageMessage = ref('')
const pageError = ref('')
const readingPage = ref(false)
async function importPage(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  pageMessage.value = ''
  pageError.value = ''
  readingPage.value = true
  const asinAtStart = props.asin,
    siteAtStart = props.marketplace
  const draftAtStart = props.modelValue
  try {
    if (file.size > 2_000_000) throw new Error('页面超过 2 MB，请改为粘贴所需评论。')
    const html = await file.text()
    if (
      props.asin !== asinAtStart ||
      props.marketplace !== siteAtStart ||
      props.modelValue !== draftAtStart
    )
      throw new Error('商品、站点或评论内容已改变，请重新选择页面。')
    const result = readAmazonReviewPage(html, asinAtStart.trim(), siteAtStart, cap.value)
    emit('update:modelValue', {
      ...result.draft,
      productTitle: props.modelValue.productTitle || result.draft.productTitle,
    })
    pageMessage.value = `页面发现 ${result.found} 条可读评论，本次载入前 ${result.draft.reviews.length} 条。请核对商品规格、原文与来源，再预览确认；页面精选顺序不代表市场偏好。`
  } catch (e) {
    pageError.value = e instanceof Error ? e.message : '页面读取失败，请改为粘贴评论。'
  } finally {
    readingPage.value = false
    input.value = ''
  }
}
const cap = computed(() => Math.max(1, Math.min(50, props.maxReviews)))
const prepared = computed(() =>
  prepareReviewImport(props.modelValue, props.asin, props.marketplace, cap.value),
)
const issues = computed(() => (attempted.value ? prepared.value.issues : []))
onMounted(() => emit('ready', null))
watch(
  [() => props.modelValue, () => props.asin, () => props.marketplace, cap],
  () => {
    showPreview.value = false
    confirmed.value = false
    sameProduct.value = false
    emit('ready', null)
  },
  { deep: true },
)
function editProduct(event: Event) {
  emit('update:modelValue', {
    ...props.modelValue,
    productTitle: (event.target as HTMLInputElement).value,
  })
}
function editReview(
  index: number,
  field: keyof ReviewImportDraft['reviews'][number],
  value: string,
) {
  emit('update:modelValue', {
    ...props.modelValue,
    reviews: props.modelValue.reviews.map((review, i) =>
      i === index ? { ...review, [field]: value } : review,
    ),
  })
}
function add() {
  if (props.modelValue.reviews.length < cap.value)
    emit('update:modelValue', {
      ...props.modelValue,
      reviews: [...props.modelValue.reviews, emptyReview()],
    })
}
function remove(index: number) {
  emit('update:modelValue', {
    ...props.modelValue,
    reviews: props.modelValue.reviews.filter((_, i) => i !== index),
  })
}
function preview() {
  attempted.value = true
  showPreview.value = !!prepared.value.payload
}
function confirm() {
  if (!sameProduct.value || !prepared.value.payload) return
  confirmed.value = true
  emit('ready', structuredClone(prepared.value.payload))
}
const invalid = (field: string) => issues.value.some((issue) => issue.field === field)
function backToEdit() {
  showPreview.value = false
  confirmed.value = false
  sameProduct.value = false
  emit('ready', null)
}
</script>

<template>
  <section class="review-import" aria-label="真实评论导入">
    <h3>粘贴真实评论</h3>
    <p class="field-hint">本次最多 {{ cap }} 条。只需评论原文和来源链接，预览不会调用 AI。</p>
    <template v-if="!showPreview">
      <details class="review-page-import">
        <summary>从已登录浏览器保存的页面读取评论</summary>
        <p class="field-hint">
          先在电脑浏览器登录 Amazon 并打开这个商品的评论，看到正文后按 Ctrl+S 保存为
          HTML，再选择该文件。仅在本机提取评论原文与评论 ID；不会上传整个网页、密码或
          Cookie。当前只支持 HTML 页面，无法读取时仍可手动粘贴。
        </p>
        <label class="field-label" for="saved-review-page">选择已保存的 Amazon 评论页面</label>
        <input
          id="saved-review-page"
          type="file"
          accept=".html,.htm,text/html"
          :disabled="readingPage"
          @change="importPage"
        />
        <p v-if="readingPage" class="field-hint" role="status">正在本机读取评论…</p>
        <p v-if="pageMessage" class="field-hint" role="status">{{ pageMessage }}</p>
        <p v-if="pageError" class="import-page-error" role="alert">{{ pageError }}</p>
      </details>
      <label class="field-label" for="import-product-title">商品名称 *</label>
      <input
        id="import-product-title"
        :value="modelValue.productTitle"
        maxlength="400"
        :aria-invalid="invalid('productTitle')"
        @input="editProduct"
      />
      <fieldset
        v-for="(review, index) in modelValue.reviews"
        :key="index"
        class="import-review-row"
      >
        <legend>评论 {{ index + 1 }}</legend>
        <button
          v-if="modelValue.reviews.length > 1"
          type="button"
          class="text-button remove-review"
          :aria-label="`删除导入评论 ${index + 1}`"
          @click="remove(index)"
        >
          删除这条
        </button>
        <label class="field-label" :for="`import-text-${index}`">评论 {{ index + 1 }} 原文 *</label>
        <textarea
          :id="`import-text-${index}`"
          :value="review.text"
          rows="5"
          maxlength="10000"
          placeholder="粘贴消费者实际写下的内容，不要填 AI 改写或译文"
          :aria-invalid="invalid(`reviews.${index}.text`)"
          @input="editReview(index, 'text', ($event.target as HTMLTextAreaElement).value)"
        />
        <label class="field-label" :for="`import-url-${index}`"
          >评论 {{ index + 1 }} 来源链接 *</label
        >
        <input
          :id="`import-url-${index}`"
          :value="review.sourceUrl"
          type="url"
          maxlength="2000"
          placeholder="https://www.amazon.com/gp/customer-reviews/…"
          :aria-invalid="invalid(`reviews.${index}.sourceUrl`)"
          @input="editReview(index, 'sourceUrl', ($event.target as HTMLInputElement).value)"
        />
        <p class="field-hint">点击评论标题，复制打开后的链接。商品页和登录页不能作为评论来源。</p>
        <details class="import-optional">
          <summary>补充标题、日期或星级（选填）</summary>
          <label class="field-label" :for="`import-title-${index}`"
            >评论 {{ index + 1 }} 标题</label
          >
          <input
            :id="`import-title-${index}`"
            :value="review.title"
            maxlength="400"
            @input="editReview(index, 'title', ($event.target as HTMLInputElement).value)"
          />
          <label class="field-label" :for="`import-date-${index}`"
            >评论 {{ index + 1 }} 发布日期</label
          >
          <input
            :id="`import-date-${index}`"
            :value="review.publishedAt"
            type="date"
            @input="editReview(index, 'publishedAt', ($event.target as HTMLInputElement).value)"
          />
          <label class="field-label" :for="`import-rating-${index}`"
            >评论 {{ index + 1 }} 星级</label
          >
          <select
            :id="`import-rating-${index}`"
            :value="review.rating"
            @change="editReview(index, 'rating', ($event.target as HTMLSelectElement).value)"
          >
            <option value="">未提供</option>
            <option v-for="star in 5" :key="star" :value="String(star)">{{ star }} 星</option>
          </select>
        </details>
      </fieldset>
      <button
        type="button"
        class="text-button"
        :disabled="modelValue.reviews.length >= cap"
        @click="add"
      >
        添加一条评论（{{ modelValue.reviews.length }}/{{ cap }}）
      </button>
      <div v-if="issues.length" class="import-errors" role="alert">
        <p>请检查以下内容：</p>
        <ul>
          <li v-for="issue in issues" :key="issue.field">{{ issue.message }}</li>
        </ul>
      </div>
      <button type="button" class="button secondary small import-preview-button" @click="preview">
        预览评论
      </button>
    </template>
    <div v-if="showPreview && prepared.payload" class="import-preview" aria-label="评论导入预览">
      <h4>核对即将导入的内容</h4>
      <p>
        {{ prepared.payload.product_title }} · {{ marketplace }} 站 ·
        {{ prepared.payload.reviews.length }} 条
      </p>
      <article
        v-for="(review, index) in prepared.payload.reviews"
        :key="review.review_id"
        class="import-preview-review"
      >
        <strong>评论 {{ index + 1 }}{{ review.title ? ` · ${review.title}` : '' }}</strong>
        <p class="import-original">{{ review.text }}</p>
        <a :href="review.source_url" target="_blank" rel="noopener noreferrer">核对原始来源 ↗</a>
        <p class="field-hint">
          {{ review.asin }} · {{ review.published_at || '日期未提供' }} ·
          {{ review.rating ? `${review.rating} 星` : '星级未提供' }}
        </p>
      </article>
      <label class="import-agreement"
        ><input
          v-model="sameProduct"
          type="checkbox"
          :disabled="confirmed"
        />这些评论来自所选商品的同一 ASIN 和规格，我已核对原文与来源。</label
      >
      <p class="field-hint">
        确认仅将评论放入本次分析。点击下方“分析已导入评论”后，才会提交给模型；不触发 Amazon
        自动采集。
      </p>
      <button
        type="button"
        class="button secondary small"
        :disabled="!sameProduct || confirmed"
        @click="confirm"
      >
        {{ confirmed ? '已确认导入' : `确认导入 ${prepared.payload.reviews.length} 条评论` }}
      </button>
      <p v-if="confirmed" role="status">评论已准备好，可继续核对卖点并开始分析。</p>
      <button type="button" class="text-button back-to-edit" @click="backToEdit">
        返回编辑评论
      </button>
    </div>
  </section>
</template>

<style scoped>
.review-page-import {
  margin: 16px 0 24px;
  padding: 16px 0;
  border-block: 1px solid var(--line);
}
.review-page-import summary {
  cursor: pointer;
  color: var(--teal-dark);
  font-size: 14px;
}
.review-page-import .field-hint {
  margin-top: 12px;
}
.import-page-error {
  color: #973b3b;
  margin: 12px 0;
  font-size: 14px;
  line-height: 1.7;
}
.review-import {
  min-width: 0;
}
.back-to-edit {
  display: block;
  margin-top: 16px;
}
.review-import h3,
.import-preview h4 {
  font-size: 14px;
  font-weight: 600;
}
.import-review-row {
  margin-top: 20px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
  min-width: 0;
}
.import-review-row legend {
  font-size: 13px;
  font-weight: 600;
  padding-right: 8px;
}
.remove-review {
  display: block;
  margin-left: auto;
}
.import-optional {
  margin: 12px 0 16px;
}
.import-optional summary {
  cursor: pointer;
  font-size: 12px;
  color: var(--muted);
}
.import-errors {
  margin: 12px 0;
  color: #973b3b;
  font-size: 13px;
}
.import-errors ul {
  padding-left: 18px;
}
.import-preview-button {
  display: block;
  margin-top: 16px;
}
.import-preview {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
  font-size: 13px;
  overflow-wrap: anywhere;
}
.import-preview > p {
  margin: 8px 0 12px;
}
.import-preview-review {
  margin: 16px 0;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line);
}
.import-original {
  white-space: pre-wrap;
  margin: 8px 0;
  line-height: 1.8;
}
.import-preview-review a {
  color: var(--teal-dark);
  text-decoration: underline;
}
.import-agreement {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin: 16px 0;
  line-height: 1.7;
}
.import-agreement input {
  width: 16px;
  height: 16px;
  flex: 0 0 16px;
  margin-top: 4px;
  accent-color: var(--teal);
}
</style>
