<script setup lang="ts">
import { ArrowRight, Eye, EyeOff, LoaderCircle, ArrowUpRight, Globe2, Ship } from 'lucide-vue-next'
import worldLand from '~/assets/images/world-land.svg?url'
import { setLiveAccessCode } from '~/services/api'
// Illustrative routes express global reach; they are not claims of connected data markets.
const routes = [
  { name: '北美 · US', x: 62, y: 56, dx: -3, dy: 8, path: 'M301 59 Q180 -3 62 56' },
  { name: '加拿大 · CA', x: 64, y: 37, dx: -8, dy: -6, path: 'M301 59 Q170 -20 64 37' },
  { name: '拉美 · BR', x: 113, y: 117, dx: -17, dy: 8, path: 'M301 59 Q185 40 113 117' },
  { name: '欧洲 · DE', x: 185, y: 35, dx: -22, dy: -7, path: 'M301 59 Q246 1 185 35' },
  { name: '中东 · AE', x: 216, y: 67, dx: -20, dy: 9, path: 'M301 59 Q262 34 216 67' },
  { name: '东南亚 · SG', x: 285, y: 91, dx: -24, dy: 7, path: 'M301 59 Q318 77 285 91' },
  { name: '日本 · JP', x: 326, y: 51, dx: 1, dy: -5, path: 'M301 59 Q312 37 326 51' },
  { name: '大洋洲 · AU', x: 315, y: 128, dx: -7, dy: 9, path: 'M301 59 Q340 95 315 128' },
]
const route = useRoute()
const auth = useBrowserAuth()
const username = ref('')
const password = ref('')
const visible = ref(false)
const busy = ref(false)
const hydrated = ref(false)
onMounted(() => {
  hydrated.value = true
})
const error = ref('')
const destination = computed(() => {
  const value = route.query.next
  return typeof value === 'string' &&
    /^\/(?:workspace|legacy-workspace|legacy-overview|zhihu|projects|research)?(?:[?][^\\]*)?$/.test(value)
    ? value
    : '/'
})
const judgeLoginPage = computed(() => destination.value === '/workspace?judge=1')
function fillDemo() {
  username.value = 'demo'
  password.value = 'CrossPilot2026!'
  error.value = ''
}
async function judgeLogin() {
  if (busy.value) return
  fillDemo()
  busy.value = true
  try {
    await auth.login(username.value, password.value)
    setLiveAccessCode('')
    await navigateTo('/workspace?judge=1')
  } catch {
    error.value = '暂时无法进入，请稍后再试。'
  } finally {
    busy.value = false
  }
}
async function submit() {
  if (busy.value) return
  error.value = ''
  busy.value = true
  try {
    await auth.login(username.value.trim(), password.value)
    setLiveAccessCode('')
    await navigateTo(destination.value)
  } catch (e: unknown) {
    const failure = e as { data?: { error?: { message?: string } } }
    error.value = failure.data?.error?.message || '暂时无法登录，请稍后再试。'
  } finally {
    busy.value = false
  }
}
useHead({ title: '登录出海工作台 · 看山出海' })
</script>
<template>
  <div class="login-page">
    <!-- THESIS: A direct test login framed by the overseas markets this product researches.
    OWN-WORLD: Deep navy sea, teal routes, warm paper type; Kanshan brand forms.
    STORY: Read the public test credentials, sign in, start from a Zhihu viewpoint.
    FIRST VIEWPORT: Centered login card, visible demo credentials, geographic context around it.
    FORM: User-supplied centered-card login reference; established product extension.
    FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md -->
    <div class="login-geography" aria-hidden="true">
      <img :src="worldLand" alt="" />
      <svg viewBox="0 0 360 180">
        <path v-for="route in routes" :key="route.name" :d="route.path" />
        <circle cx="301" cy="59" r="1.2" />
        <g v-for="route in routes" :key="route.name + '-point'">
          <circle :cx="route.x" :cy="route.y" r="1" />
          <text :x="route.x + route.dx" :y="route.y + route.dy">{{ route.name }}</text>
        </g>
        <text x="293" y="67">中国 · 出发地</text>
      </svg>
    </div>
    <header class="login-top">
      <NuxtLink to="/" class="login-brand"><BrandMark />看山出海<span>出海卖点验证</span></NuxtLink
      ><span class="login-entry-label">出海研究工作台</span>
    </header>
    <div class="login-main">
      <section class="login-card" aria-labelledby="login-heading">
        <div class="login-emblem"><BrandMark /></div>
        <h1 id="login-heading">登录出海工作台</h1>
        <p class="login-intro">从知乎的一条观点，<br />走向海外消费者的真实反馈。</p>
        <div class="login-judge-entry">
          <button
            type="button"
            class="button primary"
            :disabled="busy || !hydrated"
            @click="judgeLogin"
          >
            评委一键体验 <ArrowRight :size="17" /></button
          ><span>免填账号 · 使用已存真实评论</span>
        </div>
        <details class="login-credentials" :open="!judgeLoginPage">
          <summary>使用账号密码登录</summary>
          <form @submit.prevent="submit">
            <label for="login-user">用户名</label
            ><input
              id="login-user"
              v-model="username"
              autocomplete="username"
              placeholder="请输入用户名"
              maxlength="80"
              required
              :disabled="busy || !hydrated"
            />
            <label for="login-password">密码</label>
            <div class="login-password">
              <input
                id="login-password"
                v-model="password"
                :type="visible ? 'text' : 'password'"
                autocomplete="current-password"
                placeholder="请输入密码"
                maxlength="200"
                required
                :disabled="busy || !hydrated"
              /><button
                type="button"
                :aria-label="visible ? '隐藏密码' : '显示密码'"
                @click="visible = !visible"
              >
                <EyeOff v-if="visible" :size="18" /><Eye v-else :size="18" />
              </button>
            </div>
            <p v-if="error" class="login-error" role="alert">{{ error }}</p>
            <button class="login-submit" :disabled="busy || !hydrated">
              <LoaderCircle v-if="busy" class="spin" :size="18" />{{
                busy ? '正在登录…' : '登录并开始验证'
              }}<ArrowRight v-if="!busy" :size="18" />
            </button>
          </form>
          <div class="login-test-account">
            <div>
              <strong>公开测试账号</strong
              ><button type="button" :disabled="busy || !hydrated" @click="fillDemo">
                一键填入
              </button>
            </div>
            <p>用户名 <code>demo</code></p>
            <p>密码 <code>CrossPilot2026!</code></p>
            <small
              >可体验观点整理、Amazon 自动获取与评论分析。本站公开测试号每天共享
              {{ auth.session.value.demo_model_daily_limit }} 次 AI
              调用，不代表千问账户余额；每天北京时间 08:00 重置，回看结果不计次。</small
            >
          </div>
        </details>
        <details class="login-owner">
          <summary>我是项目所有者</summary>
          <p>用户名使用 <code>owner</code>，密码使用原网站访问码。所有者保留原有接口权限。</p>
        </details>
      </section>
      <p class="login-tagline"><Globe2 :size="17" />中国的好想法，值得听见世界的回答。</p>
    </div>
    <footer class="login-footer">
      <span><Ship :size="16" />看山出海 · 为出海决策寻找依据</span
      ><span>知乎讨论 → 消费者证据 → 下一步验证</span>
    </footer>
  </div>
</template>
