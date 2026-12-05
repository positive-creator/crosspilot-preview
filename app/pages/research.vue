<script setup lang="ts">
import { Search, ArrowRight, RotateCcw } from 'lucide-vue-next'
import type { ReferenceResponse } from '~/types/reference'
import { validReferenceCard } from '~/types/reference'
const query = ref('旅行收纳包')
const submitted = ref('旅行收纳包')
const requestFetch = useRequestFetch()
const { data, status, error, refresh } = await useAsyncData(
  'reference-evidence',
  () => requestFetch<ReferenceResponse>('/api/evidence', { query: { query: submitted.value } }),
  { watch: [submitted] },
)
const l2 = computed(() => (data.value?.l2_cards || []).filter(validReferenceCard))
const l3 = computed(() => (data.value?.cards || []).filter(validReferenceCard))
const invalidCount = computed(
  () =>
    (data.value?.l2_cards.length || 0) +
    (data.value?.cards.length || 0) -
    l2.value.length -
    l3.value.length,
)
function search() {
  const value = query.value.trim()
  if (!value) return
  if (submitted.value === value) void refresh()
  else submitted.value = value
}
</script>
<template>
  <div class="reference-page">
    <header class="reference-heading">
      <div>
        <h1>中文经验与德国监管资料</h1>
        <p>先了解相关经验与风险背景，再决定要向消费者验证什么。</p>
      </div>
      <NuxtLink to="/workspace" class="text-button">去验证卖点 <ArrowRight :size="15" /></NuxtLink>
    </header>
    <div class="reference-boundary">
      <strong>这些资料不能代替消费者直接反馈。</strong>
      <p>
        知乎摘录属于 L2 中文经验，监管记录属于 L3 背景资料。当前没有德国 L1
        一手反馈，不形成支持或反对消费者偏好的结论。本页只读取历史快照，不进行实时采集或模型调用。
      </p>
    </div>
    <form class="reference-search" @submit.prevent="search">
      <label for="reference-query">产品关键词</label>
      <div>
        <input
          id="reference-query"
          v-model="query"
          maxlength="120"
          required
          placeholder="例如：旅行收纳包、背包"
        /><button type="submit" class="button primary" :disabled="status === 'pending'">
          <Search :size="15" />{{ status === 'pending' ? '检索中…' : '检索历史资料' }}
        </button>
      </div>
      <p class="help-text">
        试试「旅行收纳包」或「背包」。未知关键词可能没有快照，不会套用其他产品的资料。
      </p>
    </form>
    <div v-if="error" class="reference-error" role="alert">
      <h2>资料暂时无法加载</h2>
      <p>请稍后重试。当前未执行实时采集，也没有生成替代资料。</p>
      <button class="text-button" @click="refresh()"><RotateCcw :size="14" />重新加载</button>
    </div>
    <p v-else-if="status === 'pending'" role="status">正在查找本地历史资料…</p>
    <template v-else-if="data">
      <p class="reference-provenance">{{ data.provenance.note }}</p>
      <p v-if="invalidCount" class="reference-note" role="alert">
        {{ invalidCount }} 条资料未通过六字段校验，已拒绝展示，请核对来源文件。
      </p>
      <div class="reference-columns">
        <section aria-labelledby="l2-title">
          <div class="reference-section-heading">
            <h2 id="l2-title">中文侧经验</h2>
            <span>{{ l2.length }} 条历史摘录 · L2</span>
          </div>
          <p v-if="data.provenance.captured_at" class="reference-section-note">
            上游记录的采集日：{{ data.provenance.captured_at }}。{{
              data.provenance.raw_payload_status === 'missing'
                ? '原始 API 响应缺失，尚未独立复核，请结合知乎原文核查。'
                : ''
            }}
          </p>
          <p v-if="data.l2_notice" class="reference-note">{{ data.l2_notice }}</p>
          <p v-if="!l2.length" class="reference-empty">
            没有可用的中文经验快照。可换一个关键词，或在取得账号权限后补采资料。
          </p>
          <ReferenceCard v-for="(card, i) in l2" :key="`${card.source_url}-${i}`" :card="card" />
        </section>
        <section aria-labelledby="l3-title">
          <div class="reference-section-heading">
            <h2 id="l3-title">德国相关监管记录</h2>
            <span>{{ data.total_cards }} 条候选 · L3</span>
          </div>
          <p class="reference-section-note">
            Safety Gate 近邻品类历史警报；关键词命中不代表你的产品涉事。中文词按人工词表扩展：{{
              data.expanded_queries.join(' / ')
            }}。
          </p>
          <p v-if="!l3.length" class="reference-empty">
            没有命中相关监管记录；这不代表产品无风险，请到官方入口复核。
          </p>
          <p v-if="data.total_cards > l3.length" class="reference-note">
            当前展示前 {{ l3.length }} 条，共命中 {{ data.total_cards }} 条；请缩小关键词范围。
          </p>
          <ReferenceCard v-for="(card, i) in l3" :key="`${card.published_on}-${i}`" :card="card" />
        </section>
      </div>
      <section class="reference-next">
        <h2>接下来值得验证的问题</h2>
        <ul>
          <li v-for="question in data.questions" :key="question">{{ question }}</li>
        </ul>
        <NuxtLink to="/workspace" class="text-button"
          >带着问题回到卖点工作台 <ArrowRight :size="15"
        /></NuxtLink>
      </section>
      <p class="help-text">
        资料由同伴项目提供 ·
        <a
          :href="data.provenance.repository"
          target="_blank"
          rel="noopener noreferrer"
          class="text-button"
          >查看上游来源与许可</a
        >
        · 版本 {{ data.provenance.revision.slice(0, 7) }}
      </p>
    </template>
  </div>
</template>
