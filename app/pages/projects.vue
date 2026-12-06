<script setup lang="ts">
import {
  Plus,
  ArrowUpRight,
  FolderOpen,
  Clock,
  AlertCircle,
  RefreshCw,
  Search,
  FlaskConical,
} from 'lucide-vue-next'
import type { Project } from '~/types'
import { listResearchDrafts, type ResearchDraft } from '~/services/researchDraft'
import { readProjects, clearProjects } from '~/services/projects'
const projects = ref<Project[]>([])
const drafts = ref<ResearchDraft[]>([])
const loading = ref(true)
const error = ref('')
const draftError = ref('')
const query = ref('')
const filtered = computed(() =>
  projects.value.filter((p) =>
    `${p.name} ${p.product.market}`.toLowerCase().includes(query.value.toLowerCase()),
  ),
)
function load() {
  loading.value = true
  error.value = ''
  try {
    projects.value = readProjects()
  } catch (e) {
    error.value = e instanceof Error ? e.message : '无法读取本地项目，请检查浏览器存储权限。'
  } finally {
    try {
      drafts.value = listResearchDrafts().filter(
        (d) =>
          (d.step < 4 || !projects.value.some((p) => p.id === d.id)) &&
          (d.query || d.context || d.hypotheses.some((h) => h.text.trim())),
      )
    } catch {
      draftError.value = '草稿暂时无法读取，已完成的研究仍可查看。'
    }
    loading.value = false
  }
}
function clearCorrupted() {
  if (confirm('确认清除本地项目记录？此操作无法撤销。')) {
    try {
      clearProjects()
      load()
    } catch {
      error.value = '无法清除记录，请检查浏览器存储权限。'
    }
  }
}
const date = (s: string) =>
  new Date(s).toLocaleString('zh-CN', {
    timeZone: 'Asia/Shanghai',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  })
onMounted(load)
</script>
<template>
  <div class="history-page">
    <div class="page-title-row">
      <div>
        <h1>我的研究</h1>
        <p>继续草稿，或回看已完成的研究。</p>
      </div>
      <NuxtLink to="/workspace?new=1" class="button primary"><Plus :size="17" />新建研究</NuxtLink>
    </div>
    <p v-if="draftError" class="flow-muted" role="status">{{ draftError }}</p>
    <section v-if="drafts.length" class="flow-draft-list">
      <h2>进行中的研究</h2>
      <NuxtLink v-for="d in drafts" :key="d.id" :to="{ path: '/workspace', query: { draft: d.id } }"
        ><div>
          <strong>{{ d.title }}</strong><span
            >第 {{ d.step }} 步 ·
            {{ ['找观点', '确认问题', '对照证据', '形成讨论'][d.step - 1] }}</span
          >
        </div>
        <span>继续 <ArrowUpRight :size="15" /></span
      ></NuxtLink>
    </section>
    <div class="history-surface">
      <div class="history-toolbar">
        <h2>
          我的项目 <span>{{ projects.length }}</span>
        </h2>
        <label class="search-field"
          ><Search :size="16" /><input
            v-model="query"
            placeholder="搜索项目或目标市场"
            aria-label="搜索项目"
        /></label>
      </div>
      <div v-if="loading" class="state-block" role="status">
        <RefreshCw :size="30" class="spin" />
        <h3>正在读取本地项目…</h3>
      </div>
      <div v-else-if="error" class="state-block" role="alert">
        <AlertCircle :size="32" />
        <h3>项目记录暂时无法读取</h3>
        <p>{{ error }}</p>
        <div class="button-row">
          <button class="button secondary" @click="load">重试</button
          ><button class="button secondary" @click="clearCorrupted">清除本地记录</button>
        </div>
      </div>
      <div v-else-if="!filtered.length" class="state-block">
        <FolderOpen :size="40" />
        <h3>{{ query ? '没有找到匹配项目' : '你的第一份验证，还未开始。' }}</h3>
        <p>
          {{
            query
              ? '试试其他项目名称，或清空搜索条件。'
              : '完成一次真实分析后，产品资料、假设和证据将自动保存在这里。'
          }}
        </p>
        <button v-if="query" class="button secondary" @click="query = ''">清空搜索</button
        ><NuxtLink v-else to="/workspace?new=1" class="button primary"
          >开始第一份研究 <ArrowUpRight :size="16"
        /></NuxtLink>
      </div>
      <div v-else class="project-table-wrap">
        <table class="project-table">
          <thead>
            <tr>
              <th>项目名称 / 商品</th>
              <th>目标市场</th>
              <th>创建时间（北京时间）</th>
              <th>分析状态</th>
              <th><span class="sr-only">操作</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="project in filtered" :key="project.id">
              <td>
                <div class="project-name">
                  <span class="project-icon"><FolderOpen :size="19" /></span>
                  <div>
                    <strong>{{ project.name }}</strong><small
                      >{{ project.product.name }} · {{ project.hypotheses.length }} 条假设</small
                    >
                  </div>
                </div>
              </td>
              <td>{{ project.product.market }}</td>
              <td class="date-cell">{{ date(project.createdAt) }}</td>
              <td>
                <span class="status-badge supported">{{ '分析完成' }}</span>
              </td>
              <td>
                <NuxtLink
                  :to="{ path: '/workspace', query: { project: project.id } }"
                  class="text-link"
                  >查看项目 <ArrowUpRight :size="15"
                /></NuxtLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <p class="history-tip">
      <Clock :size="14" />自动保存最近 50 个项目；同一项目重新分析会更新本地记录。
    </p>
  </div>
</template>
