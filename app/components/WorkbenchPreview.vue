<script setup lang="ts">
import { ArrowRight, Check, FileText, CircleDot, FlaskConical } from 'lucide-vue-next'
import { demoHypotheses, demoResults } from '~/data/demo'
const selected = ref('compartments')
const ready = ref(false)
onMounted(() => (ready.value = true))
const result = computed(() => demoResults.find((r) => r.hypothesisId === selected.value)!)
</script>
<template>
  <div class="product-preview">
    <div class="preview-toolbar">
      <span><FileText :size="15" />旅行收纳包 · 卖点验证</span
      ><span class="mock-label">交互预览 · 模拟示例</span
      ><NuxtLink to="/workspace?demo=1">打开工作台 <ArrowRight :size="14" /></NuxtLink>
    </div>
    <div class="preview-columns">
      <div class="preview-left">
        <h4>待验证卖点</h4>
        <button
          v-for="(h, index) in demoHypotheses"
          :key="h.id"
          :class="{ selected: selected === h.id }"
          :disabled="!ready"
          @click="selected = h.id"
        >
          <span class="preview-hypothesis-number">0{{ index + 1 }}</span
          ><strong>{{ h.text }}</strong
          ><EvidenceStatus :status="h.scenario!" /></button
        ><span class="preview-edit-hint">点击卖点，切换不同证据状态</span>
      </div>
      <div class="preview-middle">
        <div class="section-line">
          <h4>证据对照</h4>
          <EvidenceStatus :status="result.status" />
        </div>
        <h3>{{ result.summary }}</h3>
        <div v-if="result.evidence.length" class="preview-quotes">
          <div v-for="ev in result.evidence" :key="ev.id">
            <span class="judgment" :class="ev.judgment">{{
              ev.judgment === 'support' ? '支持观点' : '反对观点'
            }}</span>
            <p>{{ ev.translation }}</p>
            <small>消费者直接反馈 · 模拟示例</small>
          </div>
        </div>
        <div v-else class="preview-gap">
          <CircleDot :size="20" /><strong>没有价格对照，当前无法判断。</strong>
          <p>缺少支付意愿与质量预期数据。</p>
        </div>
        <div class="preview-boundary"><span>结论的边界</span>{{ result.gaps[0] }}</div>
      </div>
      <div class="preview-right">
        <h4><FlaskConical :size="14" />下一步验证</h4>
        <p class="preview-question">{{ result.experiment.questions[0] }}</p>
        <div class="preview-plan">
          <span v-for="action in result.experiment.actions" :key="action"
            ><Check :size="13" />{{ action }}</span
          >
        </div>
        <NuxtLink to="/workspace?demo=1">查看完整验证计划 <ArrowRight :size="14" /></NuxtLink>
      </div>
    </div>
  </div>
</template>
