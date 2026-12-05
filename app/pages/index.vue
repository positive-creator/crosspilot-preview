<script setup lang="ts">
import { ArrowRight, Plus, FolderOpen, Globe2, ArrowUpRight, AlertCircle } from 'lucide-vue-next'
import { fetchHealth } from '~/services/api'
import { readProjects } from '~/services/projects'
import type { ApiHealth } from '~/types/api'
import type { Project } from '~/types'
const health = ref<ApiHealth | null>(null)
const recent = ref<Project[]>([])
const error = ref('')
onMounted(async () => {
  try {
    recent.value = readProjects().slice(0, 4)
  } catch (e) {
    error.value = e instanceof Error ? e.message : '无法读取本地历史'
  }
  try {
    health.value = await fetchHealth()
  } catch {
    error.value = '服务暂时无法连接，请稍后重试。'
  }
})
</script>
<template>
  <div class="research-overview">
    <section class="overview-introduction">
      <div>
        <h1>看见山外，<br />让好想法走向世界。</h1>
        <p>从知乎的一条观点出发，用海外消费者的原话，检验你的下一个卖点。</p>
        <div class="hero-actions">
          <NuxtLink to="/workspace" class="button voyage-primary"
            ><Plus :size="17" />新建卖点研究</NuxtLink
          ><NuxtLink to="/zhihu" class="button voyage-secondary"
            >从知乎观点开始 <ArrowRight :size="17"
          /></NuxtLink>
        </div>
      </div>
      <figure>
        <img
          src="~/assets/images/kanshan-ocean.webp"
          width="1672"
          height="941"
          alt="蓝调山海与远航货轮"
        />
        <figcaption><BrandMark />看山出海 · 为判断寻找依据</figcaption>
      </figure>
    </section>
    <p v-if="error" class="overview-error" role="alert"><AlertCircle :size="16" />{{ error }}</p>
    <section class="overview-research">
      <div class="section-line">
        <h2>继续你的研究</h2>
        <NuxtLink to="/projects" class="text-link">全部项目 <ArrowUpRight :size="16" /></NuxtLink>
      </div>
      <div v-if="recent.length" class="overview-projects">
        <NuxtLink
          v-for="p in recent"
          :key="p.id"
          :to="{ path: '/workspace', query: { project: p.id } }"
          ><FolderOpen :size="22" />
          <div>
            <h3>{{ p.product.name }}</h3>
            <p>{{ p.product.market }} · {{ p.hypotheses.length }} 条卖点</p>
          </div>
          <ArrowUpRight :size="18"
        /></NuxtLink>
      </div>
      <div v-else class="overview-empty">
        <FolderOpen :size="28" />
        <div>
          <h3>研究，从一个具体问题开始。</h3>
          <p>创建研究，导入真实评论，完成后就可以在这里继续查看。</p>
        </div>
        <NuxtLink to="/workspace" class="text-link"
          >创建第一份研究 <ArrowRight :size="16"
        /></NuxtLink>
      </div>
    </section>
    <section class="overview-sources">
      <div>
        <Globe2 :size="24" />
        <h2>原话、判断、行动，连成一条线。</h2>
        <p>知乎观点明确问题，评论原文提供依据，AI 梳理分歧，再把发现带回讨论。</p>
        <NuxtLink to="/research" class="text-link"
          >查看已有来源资料 <ArrowRight :size="16"
        /></NuxtLink>
      </div>
      <div class="overview-service">
        <h3>分析服务</h3>
        <p>
          {{
            health?.model_configured && health?.model_authorized
              ? `AI 已连接 · ${health.model_name}`
              : health
                ? 'AI 尚未就绪，请检查服务配置'
                : '正在检查服务连接'
          }}
        </p>
        <a
          v-if="health?.preview_ai_available && health.preview_task_id"
          :href="`/workspace?task=${health.preview_task_id}`"
          class="text-link"
          >打开已完成的真实 AI 研究 <ArrowUpRight :size="16"
        /></a>
      </div>
    </section>
  </div>
</template>
