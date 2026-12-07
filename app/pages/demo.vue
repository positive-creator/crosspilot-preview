<script setup lang="ts">
import { ArrowUpRight, Download, RotateCcw } from 'lucide-vue-next'

useHead({
  title: '看山出海 · 产品演示',
  meta: [
    {
      name: 'description',
      content:
        '4分29秒了解看山出海：从知乎观点出发，对照海外消费者反馈，把产品想法变成可验证的问题。中文旁白，1080p同步字幕。',
    },
  ],
})

const video = ref<HTMLVideoElement | null>(null)
const time = ref(0)
const failed = ref(false)
const playingError = ref('')
const pendingSeek = ref<number | null>(null)
onMounted(() => {
  // A media request can fail before Vue hydrates the server-rendered player.
  if (video.value?.error || video.value?.networkState === 3) failed.value = true
})
const direction =
  '<!-- THESIS: The film leads; visitors watch without signing in. OWN-WORLD: Existing navy canvas, silver-blue controls, mountain brand. STORY: Watch the normal four-step research flow, then enter the workspace. FIRST VIEWPORT: Compact brand header, short title, large 16:9 film, four seek controls below. FORM: User-specified cinema page from the supplied reference; no concept seed needed. FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md -->'
const film = '/demo-video'
const project =
  'https://www.zhihu.com/hackathon/project/30355?activity_code=zhihu_hackathon_2026_p3'
const chapters = [
  { start: 47.36, label: '找观点', stamp: '00:47', description: '先读 AI 概括，再核对来源。' },
  { start: 100.984, label: '确认问题', stamp: '01:41', description: '把经验变成可验证的问题。' },
  { start: 130.112, label: '对照证据', stamp: '02:10', description: '核对真实评论，看清分歧。' },
  { start: 211.375, label: '形成讨论', stamp: '03:31', description: '带着依据与下一步回到知乎。' },
]
const active = computed(() => chapters.findLastIndex((chapter) => time.value >= chapter.start))
async function playAt(seconds: number) {
  const player = video.value
  if (!player) return
  playingError.value = ''
  pendingSeek.value = seconds
  if (player.readyState > 0) {
    player.currentTime = seconds
    pendingSeek.value = null
  }
  try {
    await player.play()
  } catch {
    playingError.value = '请点击播放器中的播放按钮，继续观看所选章节。'
  }
}
function loaded() {
  failed.value = false
  if (video.value && pendingSeek.value !== null) {
    video.value.currentTime = pendingSeek.value
    pendingSeek.value = null
  }
}
function retry() {
  failed.value = false
  playingError.value = ''
  pendingSeek.value = null
  video.value?.load()
}
</script>

<template>
  <div class="film-page">
    <span hidden v-html="direction" />
    <header class="film-header">
      <NuxtLink to="/demo" class="film-brand" aria-label="看山出海 产品演示"
        ><BrandMark /><span>看山出海</span></NuxtLink
      >
      <span class="film-context">知乎黑客松 · AI × 出海</span>
      <NuxtLink to="/workspace" class="film-enter">进入工作台 <ArrowUpRight :size="18" /></NuxtLink>
    </header>

    <section class="film-content" aria-labelledby="film-title">
      <div class="film-heading">
        <div>
          <h1 id="film-title">从知乎观点，到海外市场验证。</h1>
          <p>4 分 29 秒 · 1080p · 中文旁白与同步字幕</p>
        </div>
        <span class="film-description">看山出海 · 完整使用演示</span>
      </div>

      <div class="film-screen">
        <video
          ref="video"
          controls
          playsinline
          preload="metadata"
          poster="/media/kanshan-demo-cover.png"
          aria-label="看山出海产品介绍与正常使用演示，中文旁白及同步字幕"
          @loadedmetadata="loaded"
          @timeupdate="time = video?.currentTime ?? 0"
          @error="failed = true"
        >
          <source :src="film" type="video/mp4" @error="failed = true" />
          <track
            kind="chapters"
            src="/media/kanshan-chapters.vtt"
            srclang="zh"
            label="演示章节"
            default
          />
          您的浏览器暂不支持视频播放，可使用下方的原片下载链接。
        </video>
      </div>
      <div v-if="failed" class="film-error" role="alert">
        <p>视频暂时未能加载，请重试，或前往知乎观看。</p>
        <button @click="retry"><RotateCcw :size="16" />重新加载</button>
        <a href="https://zhuanlan.zhihu.com/p/2113201041298793917" target="_blank" rel="noopener"
          >在知乎观看 <ArrowUpRight :size="15"
        /></a>
      </div>
      <p v-if="playingError" class="film-hint" role="status">{{ playingError }}</p>

      <nav class="film-chapters" aria-label="跳转到演示章节">
        <button
          v-for="(chapter, index) in chapters"
          :key="chapter.start"
          :aria-pressed="active === index"
          @click="playAt(chapter.start)"
        >
          <span class="film-chapter-title"
            ><time>{{ chapter.stamp }}</time
            ><strong>{{ chapter.label }}</strong
            ><ArrowUpRight :size="15"
          /></span>
          <span class="film-chapter-description">{{ chapter.description }}</span>
        </button>
      </nav>

      <div class="film-summary">
        <p>让有启发的经验，成为可以核对、验证、继续讨论的问题。</p>
        <button @click="playAt(0)">从头观看 <RotateCcw :size="14" /></button>
      </div>
    </section>
    <footer class="film-footer">
      <a :href="project" target="_blank" rel="noopener"
        >知乎黑客松 · 看山出海 <ArrowUpRight :size="14" /></a
      ><a :href="film" download="看山出海-产品演示.mp4"
        ><Download :size="15" />下载 1080p 原片 · 21 MB</a
      >
    </footer>
  </div>
</template>

<style scoped>
.film-page {
  min-height: 100dvh;
  color: var(--ink);
  background: var(--canvas);
}
.film-header {
  min-height: 84px;
  display: flex;
  align-items: center;
  gap: 28px;
  padding: 18px max(32px, calc((100% - 1320px) / 2));
  border-bottom: 1px solid var(--line);
  background: #071827;
}
.film-brand {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  color: var(--ink);
  font-size: 23px;
  font-weight: 650;
  white-space: nowrap;
  text-decoration: none;
}
.film-brand :deep(svg) {
  width: 34px;
  height: 34px;
  color: #a9c9ef;
}
.film-context {
  font-size: 14px;
  color: var(--muted);
}
.film-enter {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 11px 18px;
  border-radius: 8px;
  background: #a9c9ef;
  color: #09213b;
  font-weight: 650;
  white-space: nowrap;
  text-decoration: none;
}
.film-enter:hover {
  background: #c4dcf7;
}
.film-content {
  max-width: 1320px;
  margin: 0 auto;
  padding: 42px 32px 0;
}
.film-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 24px;
}
.film-heading h1 {
  font-size: clamp(23px, 2.3vw, 34px);
  font-weight: 650;
  letter-spacing: -0.025em;
  line-height: 1.4;
  text-wrap: balance;
  margin: 0;
}
.film-heading p {
  color: var(--muted);
  font-size: 14px;
  line-height: 1.7;
  margin-top: 9px;
}
.film-description {
  color: var(--muted);
  font-size: 13px;
  white-space: nowrap;
  padding-bottom: 3px;
}
.film-screen {
  overflow: hidden;
  border-radius: 12px;
  background: #030c17;
}
.film-screen video {
  display: block;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: #030c17;
}
.film-chapters {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-top: 26px;
  border-bottom: 1px solid var(--line);
}
.film-chapters button {
  text-align: left;
  padding: 14px 20px 20px;
  border-top: 2px solid transparent;
  color: var(--muted);
  background: transparent;
  min-width: 0;
  cursor: pointer;
}
.film-chapters button:first-child {
  padding-left: 0;
}
.film-chapters button:hover,
.film-chapters button[aria-pressed='true'] {
  border-top-color: #a9c9ef;
  color: var(--ink);
  background: #102238;
}
.film-chapter-title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 9px;
  font-size: 16px;
  color: #c4dcf7;
}
.film-chapter-title time {
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.film-chapter-title svg {
  margin-left: auto;
  flex-shrink: 0;
}
.film-chapter-description {
  font-size: 13px;
  line-height: 1.65;
}
.film-summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding-block: 24px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.8;
}
.film-summary button,
.film-error button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  white-space: nowrap;
  color: #c4dcf7;
  cursor: pointer;
  min-height: 44px;
}
.film-footer {
  display: flex;
  justify-content: space-between;
  gap: 24px;
  max-width: 1320px;
  margin: 12px auto 0;
  padding: 24px 32px 36px;
  color: var(--muted);
  font-size: 13px;
}
.film-footer a,
.film-error a {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
}
.film-footer a:hover,
.film-summary button:hover {
  color: #fff;
}
.film-error {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
  padding: 18px 0;
  color: #f0cbb0;
  font-size: 14px;
}
.film-hint {
  margin-top: 12px;
  color: var(--muted);
}
:is(a, button, video):focus-visible {
  outline: 2px solid #c4dcf7;
  outline-offset: 5px;
}
@media (max-width: 900px) {
  .film-description {
    display: none;
  }
  .film-header {
    gap: 20px;
  }
  .film-chapters button {
    padding-inline: 14px;
  }
}
@media (max-width: 600px) {
  .film-header {
    min-height: 72px;
    padding: 14px 20px;
    gap: 12px;
  }
  .film-brand {
    font-size: 19px;
    gap: 8px;
  }
  .film-brand :deep(svg) {
    width: 29px;
    height: 29px;
  }
  .film-context {
    display: none;
  }
  .film-enter {
    padding: 10px 12px;
    font-size: 13px;
    gap: 5px;
  }
  .film-content {
    padding: 28px 20px 0;
  }
  .film-heading {
    margin-bottom: 20px;
  }
  .film-heading p {
    font-size: 12px;
  }
  .film-screen {
    border-radius: 8px;
  }
  .film-chapters {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    margin-top: 18px;
    gap: 0 16px;
  }
  .film-chapters button,
  .film-chapters button:first-child {
    padding: 15px 0 18px;
  }
  .film-chapter-title {
    font-size: 15px;
    gap: 9px;
  }
  .film-chapter-description {
    font-size: 12px;
  }
  .film-summary {
    align-items: flex-start;
    gap: 6px;
    flex-direction: column;
    font-size: 13px;
    padding-block: 20px;
  }
  .film-summary p {
    max-width: 29ch;
  }
  .film-footer {
    margin-top: 0;
    flex-direction: column;
    gap: 16px;
    padding: 20px 20px 32px;
    border-top: 1px solid var(--line);
  }
}
</style>
