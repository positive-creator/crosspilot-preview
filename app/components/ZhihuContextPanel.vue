<script setup lang="ts">
import { ExternalLink } from 'lucide-vue-next'
import type { ZhihuContext } from '~/types/zhihu'
import { sourceLabels } from '~/services/zhihu'
defineProps<{ context: ZhihuContext }>()
</script>
<template>
  <section class="zhihu-context">
    <div>
      <h2>这次验证从一个知乎观点开始</h2>
      <span>{{ sourceLabels[context.origin] }} · {{ context.author || '作者未记录' }}</span>
    </div>
    <blockquote>{{ context.excerpt }}</blockquote>
    <div>
      <a :href="context.source_url" target="_blank" rel="noopener noreferrer"
        >{{ context.title }} <ExternalLink :size="13" /></a
      ><span>仅作为待验证观点；不计入海外消费者支持率。</span>
    </div>
  </section>
</template>
