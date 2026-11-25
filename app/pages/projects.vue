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
import { readProjects, clearProjects } from '~/services/projects'
const projects = ref<Project[]>([])
const loading = ref(true)
const error = ref('')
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
        <h1>历史验证项目</h1>
        <p>保留每一次假设，回看每一步判断。</p>
      </div>
      <NuxtLink to="/workspace" class="button primary"><Plus :size="17" />新建验证项目</NuxtLink>
    </div>
    <div class="demo-banner">
      <FlaskConical :size="17" />
      <p>
        这里保存当前浏览器的演示与真实分析摘要。原始采集数据保存在后端；更换设备或清除浏览器数据后，本地历史不会保留。
      </p>
    </div>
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
              : '完成一次模拟分析后，产品资料、假设和证据将自动保存在这里。'
          }}
        </p>
        <button v-if="query" class="button secondary" @click="query = ''">清空搜索</button
        ><NuxtLink v-else to="/workspace?demo=1" class="button primary"
          >体验并保存演示项目 <ArrowUpRight :size="16"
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
                <span class="status-badge supported">{{
                  project.mode === 'live' ? '真实分析完成' : '演示分析完成'
                }}</span>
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
