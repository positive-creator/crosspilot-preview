<script setup lang="ts">
import { ChevronDown, ExternalLink, Quote, Globe2, CalendarDays } from 'lucide-vue-next'
import type { Evidence } from '~/types'
const props = defineProps<{ evidence: Evidence; index?: number; focused?: boolean }>()
const expanded = ref(false)
const excerpt = computed(() => {
  const { original, quote, simulated } = props.evidence
  if (simulated || !quote?.trim()) return null
  const start = original.indexOf(quote)
  if (start < 0) return null
  return { before: original.slice(0, start), quote, after: original.slice(start + quote.length) }
})
watch(
  () => props.focused,
  (value) => {
    if (value) expanded.value = true
  },
)
</script>
<template>
  <article
    :id="`evidence-${evidence.id}`"
    class="evidence-card"
    :class="[{ focused }, evidence.judgment]"
    tabindex="-1"
  >
    <div class="evidence-card-top">
      <span class="evidence-number"
        ><Quote :size="14" />证据 {{ String(index || 1).padStart(2, '0') }}</span
      ><span class="judgment" :class="evidence.judgment">{{
        evidence.analysisKind === 'system'
          ? '未判断'
          : { support: '支持', oppose: '反对', neutral: '中立', irrelevant: '不相关' }[
              evidence.judgment
            ]
      }}</span>
    </div>
    <p class="translation">{{ evidence.translation || evidence.original }}</p>
    <div class="quote-language">
      {{ evidence.translation ? '中文译文' : '评论原文'
      }}<span class="mock-label">{{ evidence.simulated ? '模拟示例' : '真实来源记录' }}</span>
    </div>
    <button
      class="text-button original-toggle"
      :aria-expanded="expanded"
      @click="expanded = !expanded"
    >
      {{ expanded ? '收起原文' : evidence.simulated ? '展开英文原文' : '展开评论原文'
      }}<ChevronDown :size="14" :class="{ rotated: expanded }" />
    </button>
    <div v-if="expanded">
      <div v-if="excerpt" class="quote-language">高亮部分为 AI 判断使用的原文摘录</div>
      <blockquote class="original">
        <template v-if="excerpt"
          >{{ excerpt.before }}<mark>{{ excerpt.quote }}</mark
          >{{ excerpt.after }}</template
        ><template v-else>{{ evidence.original }}</template>
      </blockquote>
    </div>
    <div v-if="evidence.reason" class="evidence-reason">
      <strong>{{ evidence.analysisKind === 'system' ? '数据展示说明' : 'AI 立场判断理由' }}</strong>
      <p>{{ evidence.reason }}</p>
      <small>{{
        evidence.analysisKind === 'system'
          ? '尚未调用 AI，不表示评论持中立立场。'
          : 'AI 推断，需结合原文复核。'
      }}</small>
    </div>
    <div class="evidence-origin">
      <span class="source-type">{{ evidence.level }}</span><span>{{ evidence.source }}</span
      ><a
        v-if="evidence.link.url"
        :href="evidence.link.url"
        target="_blank"
        rel="noopener noreferrer"
        >原始来源 <ExternalLink :size="12" /></a
      ><span v-else class="no-record">暂无原始记录</span>
    </div>
    <div class="evidence-meta">
      <span><Globe2 :size="12" />{{ evidence.language }}</span
      ><span><CalendarDays :size="12" />{{ evidence.date }}</span>
    </div>
    <p v-if="!evidence.simulated" class="evidence-sample">
      采集站点：{{
        evidence.marketplace === 'US' ? '美国站（US）' : '德国站（DE）'
      }}。评论者所在地与国籍未验证。
    </p>
    <p class="evidence-sample">样本范围：{{ evidence.sample }}</p>
    <p v-if="evidence.duplicate" class="evidence-sample">
      近重复记录：保留原文供核查，不重复计入判定样本。
    </p>
    <details class="record-details">
      <summary>记录详情 <ChevronDown :size="13" /></summary>
      <div>
        <p class="record-id">
          {{ evidence.simulated ? '示例记录标识' : '原始评论标识' }}：{{
            evidence.link.recordId || '暂无原始记录'
          }}
        </p>
        <p v-if="evidence.recordLocator" class="record-id">
          数据集定位：{{ evidence.recordLocator }}
        </p>
        <template v-if="!evidence.simulated"
          ><p>
            评分：{{ evidence.rating ?? '未提供' }} · 已验证购买：{{
              evidence.verifiedPurchase == null ? '未提供' : evidence.verifiedPurchase ? '是' : '否'
            }}
          </p>
          <p>有用票：{{ evidence.helpfulVotes ?? '未提供' }}</p>
          <p>采集时间：{{ evidence.retrievedAt || '未提供' }}</p></template
        >
      </div>
    </details>
  </article>
</template>
