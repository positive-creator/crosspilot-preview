<script setup lang="ts">
import { Compass, ArrowUpRight } from 'lucide-vue-next'
useHead({ title: '出海卖点验证入口 · CrossPilot', meta: [{ name: 'robots', content: 'noindex' }] })
</script>
<template>
  <article class="zhihu-embed">
    <div class="zhihu-embed-brand"><Compass :size="20" />CrossPilot</div>
    <h1>这个出海卖点，<br />消费者买账吗？</h1>
    <p>带上一条知乎观点，对照真实评论，找出下一步该问的问题。</p>
    <NuxtLink class="button primary" to="/zhihu" target="_blank" rel="noopener"
      >开始验证观点 <ArrowUpRight :size="16" /></NuxtLink
    ><small>可嵌入原型 · 尚未接入知乎官方板块</small>
  </article>
</template>
