<script setup lang="ts">
import { Copy, MessageCircle, ListChecks, FlaskConical } from 'lucide-vue-next'
import type { AnalysisResult } from '~/types'
const props = defineProps<{ result: AnalysisResult }>()
const { copy, feedback } = useCopy()
const checked = ref<string[]>([])
const copyAll = () =>
  copy(
    [
      props.result.summary,
      '待测试文案与验证建议，尚未验证效果。',
      ...props.result.experiment.questions,
      `A：${props.result.experiment.a}`,
      `B：${props.result.experiment.b}`,
      ...props.result.experiment.actions,
    ].join('\n'),
  )
</script>
<template>
  <div class="validation-content">
    <div class="plan-intro">
      <span class="plan-draft"><span class="demo-dot"></span>验证计划草案</span>
      <h3>
        {{
          result.status === 'refuted'
            ? '先核实反对原因，再调整卖点。'
            : result.status === 'conflict'
              ? '找到分歧背后的使用场景。'
              : result.status === 'insufficient'
                ? '先补证据，再做判断。'
                : '确认偏好，也确认边界。'
        }}
      </h3>
      <p>把当前发现，变成一次可以执行的验证。</p>
    </div>
    <div class="plan-gap">
      <span>这次要验证</span>
      <p>{{ result.gaps[0] || '进一步确认消费者的实际使用需求。' }}</p>
    </div>
    <section class="validation-section">
      <div class="section-line">
        <h3><MessageCircle :size="16" />消费者访谈</h3>
        <button
          class="icon-button"
          aria-label="复制访谈问题"
          :disabled="!result.experiment.questions.length"
          @click="copy(result.experiment.questions.join('\n'))"
        >
          <Copy :size="15" />
        </button>
      </div>
      <p class="help-text">从具体经历开始，而不是让用户赞同卖点。</p>
      <ol class="question-list">
        <li v-for="(q, index) in result.experiment.questions" :key="q">
          <span>{{ index + 1 }}</span>
          <p>{{ q }}</p>
        </li>
      </ol>
      <p v-if="!result.experiment.questions.length" class="help-text">
        尚未生成访谈问题；请先取得有效评论。
      </p>
    </section>
    <section class="validation-section">
      <div class="section-line">
        <h3><FlaskConical :size="16" />A/B 测试文案</h3>
        <button
          class="icon-button"
          aria-label="复制 A/B 文案"
          :disabled="!result.experiment.a && !result.experiment.b"
          @click="
            copy(`待测试文案（尚未验证效果）\nA：${result.experiment.a}\nB：${result.experiment.b}`)
          "
        >
          <Copy :size="15" />
        </button>
      </div>
      <p class="help-text">待测试文案 · 尚未验证效果，正式测试前需本地化。</p>
      <div class="ab-grid">
        <div>
          <span class="ab-label">A <small>方案一</small></span>
          <p>{{ result.experiment.a || '尚未生成待测试文案' }}</p>
        </div>
        <div>
          <span class="ab-label">B <small>方案二</small></span>
          <p>{{ result.experiment.b || '尚未生成待测试文案' }}</p>
        </div>
      </div>
      <p class="experiment-hint">保持受众与素材一致，比较选择及其理由。</p>
    </section>
    <section class="validation-section">
      <div class="section-line">
        <h3><ListChecks :size="16" />下一步行动</h3>
        <span class="action-progress"
          >{{ checked.length }} / {{ result.experiment.actions.length }}</span
        >
      </div>
      <label v-for="action in result.experiment.actions" :key="action" class="action-check"
        ><input v-model="checked" type="checkbox" :value="action" /><span>{{ action }}</span></label
      >
      <p class="field-hint">勾选仅用于当前页面的执行记录。</p>
    </section>
    <button class="button secondary full-width copy-plan" @click="copyAll">
      <Copy :size="15" />复制完整验证计划
    </button>
    <p v-if="feedback" role="status" class="copy-feedback">{{ feedback }}</p>
  </div>
</template>
