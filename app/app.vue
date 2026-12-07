<script setup lang="ts">
import { ArrowUpRight, Compass } from 'lucide-vue-next'
const route = useRoute()
const commercial = computed(() => ['/', '/workspace', '/reports'].includes(route.path))
</script>
<template>
  <div v-if="commercial" class="st-app">
    <a class="st-skip" href="#st-main">跳到主要内容</a>
    <header class="st-header">
      <NuxtLink to="/workspace" class="st-brand"
        ><Compass :size="25" /><strong>商探 <span>AI</span></strong></NuxtLink
      >
      <nav aria-label="主导航">
        <NuxtLink to="/workspace" :aria-current="route.path !== '/reports' ? 'page' : undefined"
          >分析工作台</NuxtLink
        ><NuxtLink to="/reports" :aria-current="route.path === '/reports' ? 'page' : undefined"
          >我的报告</NuxtLink
        ><NuxtLink to="/legacy-workspace">原研究流程 <ArrowUpRight :size="13" /></NuxtLink>
      </nav>
      <span class="st-version">独立体验版</span>
    </header>
    <main id="st-main"><NuxtPage :page-key="(r) => r.fullPath" /></main>
    <footer class="st-footer">
      <span>商探 AI<span class="st-footer-slogan">让商业判断，有据可循。</span></span
      ><span>仅分析你提供的数据，不承诺市场收益。</span>
    </footer>
  </div>
  <LegacyAppShell v-else />
</template>
