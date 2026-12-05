<script setup lang="ts">
import {
  ArrowRight,
  ArrowUpRight,
  Quote,
  GitCompareArrows,
  ListChecks,
  Link2,
  Globe2,
} from 'lucide-vue-next'
</script>
<template>
  <div class="home-page">
    <!-- THESIS: A Chinese viewpoint travels outward through checkable consumer evidence.
    OWN-WORLD: Midnight navy, silver-blue sea, an original coastal photograph and a mountain-wave mark.
    STORY: Understand the Zhihu-to-evidence loop, enter through test login or inspect a labeled demo.
    FIRST VIEWPORT: Left editorial headline and actions; right ocean image with a compact evidence demonstration.
    FORM: User-pinned split composition inspired by the supplied reference, independently authored visuals.
    FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md -->
    <section class="voyage-hero">
      <div class="voyage-hero-inner">
        <div class="voyage-copy">
          <h1>看见山外，<br />再向世界出发。</h1>
          <p class="voyage-purpose">从知乎观点，到海外市场验证。</p>
          <p class="voyage-description">
            一个好想法，到了海外还成立吗？<br />用消费者原话检验卖点，让 AI
            帮你找到分歧、证据缺口和下一步。
          </p>
          <div class="hero-actions">
            <NuxtLink class="button voyage-primary" to="/login?next=/zhihu"
              >登录并开始验证 <ArrowRight :size="17"
            /></NuxtLink>
            <NuxtLink class="button voyage-secondary" to="/workspace?demo=1"
              >查看演示案例 <ArrowUpRight :size="17"
            /></NuxtLink>
          </div>
          <p class="voyage-trial">登录页附公开测试账号 · 模拟案例无需登录</p>
          <div class="voyage-route">
            <span>知乎的一条观点</span><ArrowRight :size="15" /><span>海外消费者原话</span
            ><ArrowRight :size="15" /><span>验证行动</span>
          </div>
        </div>
        <div class="voyage-window">
          <img
            src="~/assets/images/kanshan-ocean.webp"
            width="1672"
            height="941"
            alt="蓝色海面上，一艘货轮驶过层叠山峦环绕的海岸"
            fetchpriority="high"
          />
          <div class="voyage-image-caption">
            <BrandMark /><span>看山出海<span>让好想法，走得更有依据。</span></span>
          </div>
          <div class="voyage-evidence">
            <div class="voyage-evidence-top">
              <span>卖点验证 · 旅行收纳包</span><span>模拟示例</span>
            </div>
            <strong>“隔层越多，真的越好吗？”</strong>
            <div class="voyage-voices">
              <p><span>支持</span>独立口袋，找东西更方便。</p>
              <p><span>反对</span>小隔层太多，反而占空间。</p>
            </div>
            <NuxtLink to="/workspace?demo=1"
              >看看 AI 如何梳理分歧 <ArrowUpRight :size="15"
            /></NuxtLink>
          </div>
        </div>
      </div>
      <div class="voyage-foundation">
        <span><Quote :size="17" />从知乎讨论出发</span
        ><span><Globe2 :size="17" />对照海外消费者反馈</span
        ><span><GitCompareArrows :size="17" />支持与反对并排看</span
        ><span><ListChecks :size="17" />带着证据回到讨论</span>
      </div>
    </section>
    <div class="voyage-preview-heading">
      <h2>好卖点，经得起多看一眼。</h2>
      <p>点选下面的假设，体验一条完整的证据链。这里是模拟演示。</p>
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
        <p>看山出海帮你建立一条可检查的判断路径。每个结论都有来源，每个未知都有下一步。</p>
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
