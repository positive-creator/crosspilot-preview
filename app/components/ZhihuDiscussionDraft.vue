<script setup lang="ts">
import { Copy, Check } from 'lucide-vue-next'
import type { ZhihuContext } from '~/types/zhihu'
import type { Hypothesis, AnalysisResult } from '~/types'
import { discussionDraft } from '~/services/zhihu'
const props = defineProps<{
  contexts?: ZhihuContext[]
  context: ZhihuContext | null
  hypotheses: Hypothesis[]
  results: AnalysisResult[]
  product: string
}>()
const draft = computed(() =>
  discussionDraft(props.context, props.hypotheses, props.results, props.product, props.contexts),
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
      <h2>把发现带回讨论</h2>
      <button class="button secondary small" @click="copy">
        <Check v-if="copied" :size="15" /><Copy v-else :size="15" />{{
          copied ? '已复制草稿' : '复制讨论草稿'
        }}
      </button>
    </div>
    <p>核对内容后复制，自行发布到知乎。</p>
    <div class="discussion-editor">
      <textarea :value="draft" readonly aria-label="知乎讨论草稿" rows="14" />
    </div>
    <p v-if="error" class="zhihu-error" role="alert">{{ error }}</p>
  </section>
</template>
