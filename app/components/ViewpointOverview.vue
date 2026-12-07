<script setup lang="ts">
defineProps<{ details?: { points: string[]; conditions: string; caveats: string } }>()
</script>
<template>
  <section v-if="details" class="viewpoint-overview" aria-label="观点完整概括">
    <h3>主要依据</h3>
    <ol>
      <li v-for="(point, index) in details.points" :key="index">{{ point }}</li>
    </ol>
    <h3>适用场景</h3>
    <p>{{ details.conditions || '原文未说明' }}</p>
    <h3>限制与缺口</h3>
    <p>{{ details.caveats || '原文未说明' }}</p>
    <small>AI 根据所提供内容整理，请结合原文核对。</small>
  </section>
</template>
