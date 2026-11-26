<script setup lang="ts">
import { ExternalLink } from 'lucide-vue-next'
import type { ReferenceCard } from '~/types/reference'
defineProps<{ card: ReferenceCard }>()
</script>
<template>
  <article class="reference-record">
    <div class="section-line">
      <span class="source-type"
        >{{ card.level }} · {{ card.level === 'L2' ? '中文经验' : '监管背景' }}</span
      >
      <span class="help-text">{{ card.language }} · {{ card.published_on }}</span>
    </div>
    <p v-if="card.level === 'L3'" class="reference-excerpt-label">
      原文摘录，最多300字符，可能截断
    </p>
    <blockquote>{{ card.excerpt }}</blockquote>
    <div class="section-line">
      <span class="help-text"
        >{{ card.sample_size === null ? '样本量未知' : `本条记录样本量 ${card.sample_size}` }} ·
        不参与偏好判定</span
      >
      <a :href="card.source_url" target="_blank" rel="noopener noreferrer" class="text-button"
        >{{ card.level === 'L2' ? '查看知乎来源' : '官方检索入口' }} <ExternalLink :size="13"
      /></a>
    </div>
    <p v-for="note in card.downgrade_reasons" :key="note" class="reference-note">{{ note }}</p>
  </article>
</template>
