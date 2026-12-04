<script setup lang="ts">
import {
  ArrowRight,
  ArrowUpRight,
  Check,
  Quote,
  ScanLine,
  GitCompareArrows,
  ListChecks,
  CircleCheck,
  CircleDashed,
  Link2,
  Globe2,
  Ship,
} from 'lucide-vue-next'
</script>
<template>
  <div class="home-page">
    <!-- A working research desk: the question leads, the interactive evidence answers.
         Preserve neutral surfaces, restrained teal, honest demo labels and source boundaries. -->
    <section class="hero">
      <h1>你的出海卖点，<br />先听听<span>消费者怎么说。</span></h1>
      <div class="hero-introduction">
        <p>
          从知乎的一条讨论出发，对照海外消费者的原话。<br />哪些有依据，哪些还要问清楚，带着发现回知乎继续聊。
        </p>
        <div class="hero-actions">
          <NuxtLink class="button primary" to="/login?next=/zhihu"
            >登录并开始验证 <ArrowRight :size="16" /></NuxtLink
          ><NuxtLink class="button secondary" to="/workspace?demo=1"
            >查看演示案例 <ArrowUpRight :size="16"
          /></NuxtLink>
        </div>
        <div class="hero-disclosure">
          <span class="demo-dot"></span>模拟案例可直接体验 · 无需登录
        </div>
      </div>
    </section>
    <div class="overseas-context" aria-label="出海研究场景">
      <span><Ship :size="18" />中国品牌出发</span><ArrowRight :size="16" /><span
        ><Globe2 :size="18" />海外市场的真实反馈</span
      ><span>把“我觉得好卖”，变成“有原文可核对”。</span>
    </div>
    <section class="home-preview" aria-label="交互式卖点验证演示"><WorkbenchPreview /></section>
    <section class="workflow-section">
      <div class="section-heading">
        <h2>从一个假设，走向有依据的下一步。</h2>
        <p>一条清楚的证据链，连接产品主张与市场验证。</p>
      </div>
      <div class="workflow">
        <div>
          <span>01</span>
          <h3>从知乎找到观点</h3>
          <p>保留来源，写下想验证的卖点</p>
        </div>
        <ArrowRight :size="18" />
        <div>
          <span>02</span>
          <h3>对照消费者证据</h3>
          <p>把相关原文与卖点放在一起</p>
        </div>
        <ArrowRight :size="18" />
        <div>
          <span>03</span>
          <h3>看见分歧与缺口</h3>
          <p>保留不同意见，明确判断边界</p>
        </div>
        <ArrowRight :size="18" />
        <div>
          <span>04</span>
          <h3>回知乎继续讨论</h3>
          <p>带上证据边界与下一步问题</p>
        </div>
      </div>
    </section>
    <section class="home-principles">
      <div class="principles-heading">
        <h2>好的判断，<br />经得起回看原文。</h2>
        <p>CrossPilot 帮你建立一条可检查的判断路径。每个结论都有来源，每个未知都有下一步。</p>
        <NuxtLink class="text-link" to="/workspace?demo=1"
          >看看一条完整的证据链 <ArrowUpRight :size="16"
        /></NuxtLink>
      </div>
      <div class="principles-list">
        <article>
          <Link2 :size="21" />
          <div>
            <h3>原文是依据，AI 是分析助手。</h3>
            <p>消费者反馈、从业经验与市场背景分开标注；结论可以回到具体证据复核。</p>
          </div>
        </article>
        <article>
          <GitCompareArrows :size="21" />
          <div>
            <h3>支持与反对，同样值得被看见。</h3>
            <p>分歧并排呈现，避免只挑选符合预期的评论。证据不足也是正常的研究结果。</p>
          </div>
        </article>
        <article>
          <ListChecks :size="21" />
          <div>
            <h3>分析之后，是一个具体的验证计划。</h3>
            <p>消费者访谈、A/B 待测试文案与行动清单，让发现落到可以执行的下一步。</p>
          </div>
        </article>
      </div>
    </section>
    <section class="home-cta">
      <div>
        <h2>下一个出海卖点，先验证。</h2>
        <p>从旅行收纳包演示开始，体验“假设 → 证据 → 行动”的完整流程。</p>
      </div>
      <NuxtLink class="button primary" to="/workspace?demo=1"
        >体验卖点验证 <ArrowRight :size="17"
      /></NuxtLink>
    </section>
  </div>
</template>
