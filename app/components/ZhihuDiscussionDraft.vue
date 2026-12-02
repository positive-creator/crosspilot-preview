<script setup lang="ts">
import { Copy, Check } from 'lucide-vue-next'
import type { ZhihuContext } from '~/types/zhihu'
import type { Hypothesis, AnalysisResult } from '~/types'
import { discussionDraft } from '~/services/zhihu'
const props = defineProps<{
  context: ZhihuContext
  hypotheses: Hypothesis[]
  results: AnalysisResult[]
  product: string
}>()
const draft = computed(() =>
  discussionDraft(props.context, props.hypotheses, props.results, props.product),
)
const copied = ref(false)
const error = ref('')
watch(draft, () => {
  copied.value = false
  error.value = ''
})
async function copy() {
  try {
    await navigator.clipboard.writeText(draft.value)
    copied.value = true
    error.value = ''
  } catch {
    error.value = '复制失败，请在下方文本框中全选并复制。'
  }
}
</script>
<template>
  <section class="zhihu-draft">
    <div>
      <h2>带回知乎继续讨论</h2>
      <button class="button secondary small" @click="copy">
        <Check v-if="copied" :size="15" /><Copy v-else :size="15" />{{
          copied ? '已复制草稿' : '复制讨论草稿'
        }}
      </button>
    </div>
    <p>基于当前来源和分析结果整理，无额外模型调用。请先核对原文与样本边界，再自行发布。</p>
    <details>
      <summary>查看和复制草稿全文</summary>
      <textarea :value="draft" readonly aria-label="知乎讨论草稿" rows="14" />
    </details>
    <p v-if="error" class="zhihu-error" role="alert">{{ error }}</p>
  </section>
</template>
