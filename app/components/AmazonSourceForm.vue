<script setup lang="ts">
import type { ApiHealth } from '~/types/api'
import {
  searchAmazon,
  setLiveAccessCode,
  checkModelConnection,
  type AmazonSearchResult,
} from '~/services/api'
const props = withDefaults(
  defineProps<{
    modelValue: string
    marketplace: 'US' | 'DE'
    limit: number
    health: ApiHealth | null
    error: string
    sourceMode?: 'collect' | 'import'
  }>(),
  { sourceMode: 'collect' },
)
const emit = defineEmits<{
  'update:modelValue': [value: string]
  'update:marketplace': [value: 'US' | 'DE']
  'update:limit': [value: number]
  check: []
  'update:sourceMode': [value: 'collect' | 'import']
}>()
const keyword = ref('')
const auth = useBrowserAuth()
const checkingModel = ref(false)
const modelMessage = ref('')
async function checkModel() {
  checkingModel.value = true
  modelMessage.value = ''
  try {
    modelMessage.value = (await checkModelConnection()).message
  } catch (error) {
    modelMessage.value = error instanceof Error ? error.message : '模型连接失败。'
  } finally {
    checkingModel.value = false
  }
}
const searching = ref(false)
const searchError = ref('')
const found = ref<AmazonSearchResult | null>(null)
let searchVersion = 0
watch(
  () => props.marketplace,
  () => {
    searchVersion++
    found.value = null
    searchError.value = ''
  },
)
async function search() {
  if (!keyword.value.trim() || searching.value) return
  const version = ++searchVersion
  searching.value = true
  searchError.value = ''
  found.value = null
  try {
    const result = await searchAmazon(keyword.value.trim(), props.marketplace)
    if (version === searchVersion) found.value = result
  } catch (error) {
    if (version === searchVersion)
      searchError.value = error instanceof Error ? error.message : '搜索失败，请检查后端连接。'
  } finally {
    searching.value = false
  }
}
</script>
<template>
  <div class="amazon-source-form">
    <div class="section-line">
      <h3>Amazon 商品来源</h3>
      <button type="button" class="text-button" @click="$emit('check')">检查连接</button>
    </div>
    <p v-if="auth.session.value.authenticated" class="trial-access-note">
      {{
        auth.session.value.role === 'demo'
          ? `公开体验额度 · 今日剩余 ${auth.session.value.demo_model_remaining} / ${auth.session.value.demo_model_daily_limit} 次`
          : '所有者研究空间'
      }}
    </p>
    <details v-if="auth.session.value.role === 'demo'" class="trial-quota-help">
      <summary>额度如何计算？</summary>
      <p>
        这是本站设置的每日共享上限，不是千问账户余额。每天北京时间 08:00
        重置；查看已有结果不计次。提交 AI 分析后会占用次数，调用失败也可能计入。
      </p>
    </details>
    <template v-if="health?.live_access_required && !auth.session.value.authenticated">
      <p class="trial-access-note">
        <NuxtLink to="/login?next=/workspace">使用公开测试账号登录</NuxtLink
        >，登录后无需填写访问码。以下入口供已有访问码的项目所有者使用。
      </p>
      <label class="field-label" for="live-access-code">真实分析访问码 *</label>
      <input
        id="live-access-code"
        type="password"
        autocomplete="off"
        placeholder="输入网站所有者的访问码"
        @input="setLiveAccessCode(($event.target as HTMLInputElement).value)"
      />
      <p class="field-hint">访问码仅在当前页面内存中使用。无需填写 Amazon 或通义千问 API Key。</p>
    </template>
    <fieldset v-if="auth.session.value.role === 'owner'" class="source-method">
      <legend>评论来源</legend>
      <label
        ><input
          type="radio"
          name="review-source"
          :checked="sourceMode === 'collect'"
          @change="emit('update:sourceMode', 'collect')"
        />自动采集 Amazon</label
      >
      <label
        ><input
          type="radio"
          name="review-source"
          :checked="sourceMode === 'import'"
          @change="emit('update:sourceMode', 'import')"
        />粘贴真实评论</label
      >
    </fieldset>
    <template v-if="sourceMode === 'collect'">
      <label class="field-label" for="amazon-keyword">按关键词找商品</label>
      <input
        id="amazon-keyword"
        v-model="keyword"
        maxlength="100"
        placeholder="例如 packing cubes"
        @keydown.enter.prevent="search"
      />
      <button
        type="button"
        class="text-button"
        :disabled="searching || !keyword.trim()"
        @click="search"
      >
        {{ searching ? '正在搜索…' : '搜索商品（最多 2 条）' }}
      </button>
      <p class="field-hint">
        首次搜索预计最多 2 Credits；缓存命中不重复采集。选择商品后再读取详情和评论。
      </p>
      <p v-if="searchError" role="alert">{{ searchError }}</p>
      <div v-if="found" aria-live="polite">
        <p v-if="!found.products.length" class="field-hint">没有找到可用商品，请调整关键词。</p>
        <button
          v-for="item in found.products"
          :key="item.asin"
          type="button"
          class="search-result"
          @click="emit('update:modelValue', item.asin)"
        >
          {{ item.title || item.asin }} · 选择 {{ item.asin }}
        </button>
      </div>
    </template>
    <label class="field-label" for="amazon-input">ASIN 或商品链接 *</label
    ><input
      id="amazon-input"
      :value="modelValue"
      maxlength="500"
      placeholder="ASIN 或 Amazon 商品链接"
      @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <p class="field-hint">
      {{
        sourceMode === 'import'
          ? '评论必须属于这个商品及规格；Amazon 评论页可能混合不同变体，请逐条核对。'
          : '输入所选站点商品，或先搜索并选择。采集成功后才展示真实记录。'
      }}
    </p>
    <div class="form-grid">
      <div>
        <label class="field-label" for="marketplace">Amazon 站点</label
        ><select
          id="marketplace"
          :value="marketplace"
          @change="
            $emit('update:marketplace', ($event.target as HTMLSelectElement).value as 'US' | 'DE')
          "
        >
          <option value="US">美国站（US）</option>
          <option value="DE">德国站（DE，待实测）</option>
        </select>
      </div>
      <div v-if="sourceMode === 'collect'">
        <label class="field-label" for="review-limit">评论上限</label
        ><input
          id="review-limit"
          :value="limit"
          type="number"
          min="1"
          max="50"
          @input="$emit('update:limit', Number(($event.target as HTMLInputElement).value))"
        />
      </div>
    </div>
    <p v-if="sourceMode === 'collect'" class="field-hint">
      最多 50 条，实际上限取后端预算与输入较小值。站点不证明评论者国籍。
    </p>
    <div class="connection-status" aria-live="polite">
      <p v-if="error">{{ error }}</p>
      <template v-else-if="health"
        ><p v-if="sourceMode === 'collect'">
          数据源：{{ health.provider_configured ? '已配置' : '未配置' }}
        </p>
        <p>
          模型：{{
            health.model_configured
              ? '已配置' + (health.model_name ? ` · ${health.model_name}` : '')
              : '未配置'
          }}
        </p>
        <p v-if="sourceMode === 'collect'">
          数据采集：{{ health.collection_authorized ? '已启用，受本地预算限制' : '未启用' }}
        </p>
        <p>
          AI 判断：{{ health.model_authorized ? '已启用' : '未启用，仅展示采集原文' }}
        </p></template
      >
      <p v-else>正在检查后端连接…</p>
      <button
        v-if="health?.model_authorized && auth.session.value.role !== 'demo'"
        type="button"
        class="text-button"
        :disabled="checkingModel"
        @click="checkModel"
      >
        {{ checkingModel ? '正在验证模型…' : '验证通义千问连接（少量 Token）' }}
      </button>
      <p v-if="modelMessage" role="status">{{ modelMessage }}</p>
    </div>
  </div>
</template>

<style scoped>
.source-method {
  margin: 20px 0;
}
.source-method legend {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 8px;
}
.source-method label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  padding: 6px 0;
}
.source-method input {
  width: 16px;
  height: 16px;
  margin: 0;
  accent-color: var(--teal);
}
.search-result {
  display: block;
  width: 100%;
  padding: 10px 0;
  text-align: left;
  color: var(--teal-dark);
  border-bottom: 1px solid var(--line);
  overflow-wrap: anywhere;
}
.search-result:hover {
  text-decoration: underline;
}
.search-result:focus-visible {
  outline: 2px solid var(--teal);
  outline-offset: 2px;
}
</style>
