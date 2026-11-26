<script setup lang="ts">
import type { DecisionTrace } from '~/types'
defineProps<{ decision: DecisionTrace }>()
const percent = (value: number) => `${(value * 100).toFixed(1)}%`
</script>
<template>
  <details class="decision-trace">
    <summary>查看判定依据 · 去重后 {{ decision.n_polarized }} 条有明确立场的样本</summary>
    <div>
      <p>
        原始记录 {{ decision.n_total }} 条 · 合并近重复 {{ decision.dedup_duplicated }} 条 · 保留
        {{ decision.dedup_clusters }} 簇
      </p>
      <p>{{ decision.power_note }}</p>
      <dl v-if="decision.support_interval && decision.oppose_interval">
        <div>
          <dt>本批支持比例的 Wilson 95% 区间</dt>
          <dd>
            {{ percent(decision.support_interval.lo) }}—{{ percent(decision.support_interval.hi) }}
          </dd>
        </div>
        <div>
          <dt>本批反对比例的 Wilson 95% 区间</dt>
          <dd>
            {{ percent(decision.oppose_interval.lo) }}—{{ percent(decision.oppose_interval.hi) }}
          </dd>
        </div>
      </dl>
      <p>{{ decision.limitation }}</p>
    </div>
  </details>
</template>
