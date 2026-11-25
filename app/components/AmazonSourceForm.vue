<script setup lang="ts">
import type { ApiHealth } from '~/types/api'
defineProps<{
  modelValue: string
  marketplace: 'US' | 'DE'
  limit: number
  health: ApiHealth | null
  error: string
}>()
defineEmits<{
  'update:modelValue': [value: string]
  'update:marketplace': [value: 'US' | 'DE']
  'update:limit': [value: number]
  check: []
}>()
</script>
<template>
  <div class="amazon-source-form">
    <div class="section-line">
      <h3>Amazon 商品来源</h3>
      <button type="button" class="text-button" @click="$emit('check')">检查连接</button>
    </div>
    <label class="field-label" for="amazon-input">ASIN 或商品链接 *</label
    ><input
      id="amazon-input"
      :value="modelValue"
      maxlength="500"
      placeholder="ASIN 或 Amazon 商品链接"
      @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <p class="field-hint">预填商品 B07PVFB73Y 尚未采集，不代表已取得评论。</p>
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
      <div>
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
    <p class="field-hint">最多 50 条，实际上限取后端预算与输入较小值。站点不证明评论者国籍。</p>
    <div class="connection-status" aria-live="polite">
      <p v-if="error">{{ error }}</p>
      <template v-else-if="health"
        ><p>数据源：{{ health.provider_configured ? '已配置' : '未配置' }}</p>
        <p>模型：{{ health.model_configured ? '已配置' : '未配置' }}</p>
        <p>
          外部调用：{{
            health.collection_authorized && health.model_authorized
              ? '服务端已启用'
              : '未授权，当前不会产生采集或模型费用'
          }}
        </p></template
      >
      <p v-else>正在检查后端连接…</p>
    </div>
  </div>
</template>
