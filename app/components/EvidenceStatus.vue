<script setup lang="ts">
import { CircleCheck, CircleX, ArrowLeftRight, CircleDashed } from 'lucide-vue-next'
import type { EvidenceStatus } from '~/types'
defineProps<{ status: EvidenceStatus }>()
const labels = {
  supported: '有一定证据支持',
  refuted: '本批样本反对占优',
  conflict: '证据冲突',
  insufficient: '证据不足',
}
const icons = {
  supported: CircleCheck,
  refuted: CircleX,
  conflict: ArrowLeftRight,
  insufficient: CircleDashed,
}
</script>
<template>
  <span class="status-badge" :class="status"
    ><component :is="icons[status]" :size="13" />{{ labels[status] }}</span
  >
</template>
