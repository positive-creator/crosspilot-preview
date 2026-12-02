<script setup lang="ts">
import { ArrowUpRight } from 'lucide-vue-next'
useHead({ title: '从知乎观点开始 · CrossPilot' })
</script>
<template>
  <div class="zhihu-page">
    <header class="zhihu-heading">
      <h1>这个知乎观点，<br />放到海外市场还成立吗？</h1>
      <p>从一段讨论出发，用真实消费者评论做对照。<br />有分歧、有缺口，都可以带回知乎继续聊。</p>
    </header>
    <div class="zhihu-layout">
      <ZhihuWorkbench />
      <aside class="zhihu-guide">
        <h2>从讨论到验证，再回到讨论</h2>
        <ol>
          <li>
            <strong>选一条知乎来源</strong>
            <p>保留摘录和链接，写下想验证的观点。</p>
          </li>
          <li>
            <strong>对照海外消费者评论</strong>
            <p>填写 Amazon 商品，导入评论；由现有分析服务逐条判断相关性。</p>
          </li>
          <li>
            <strong>带着问题回到知乎</strong>
            <p>查看证据边界，复制讨论草稿，自行核对后发布。</p>
          </li>
        </ol>
        <p class="zhihu-note">知乎经验是问题的起点，不代表海外消费者整体偏好。</p>
        <NuxtLink class="text-link" to="/embed" target="_blank"
          >查看小分栏入口原型 <ArrowUpRight :size="15"
        /></NuxtLink>
        <p class="zhihu-note">
          当前为独立 H5 原型，尚未接入知乎官方板块。官方入口需要平台提供接入位置与权限。
        </p>
      </aside>
    </div>
  </div>
</template>
