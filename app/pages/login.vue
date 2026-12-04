<script setup lang="ts">
import {
  Compass,
  ArrowRight,
  Eye,
  EyeOff,
  LoaderCircle,
  ArrowUpRight,
  Globe2,
  Ship,
} from 'lucide-vue-next'
import worldLand from '~/assets/images/world-land.svg?url'
import { setLiveAccessCode } from '~/services/api'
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
  return typeof value === 'string' && /^\/(?:workspace|zhihu|projects)(?:[?][^\\]*)?$/.test(value)
    ? value
    : '/zhihu'
})
function fillDemo() {
  username.value = 'demo'
  password.value = 'CrossPilot2026!'
  error.value = ''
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
useHead({ title: '登录出海工作台 · CrossPilot' })
</script>
<template>
  <div class="login-page">
    <!-- THESIS: A direct test login framed by the overseas markets this product researches.
    OWN-WORLD: Deep navy sea, teal routes, warm paper type; incumbent CrossPilot forms.
    STORY: Read the public test credentials, sign in, start from a Zhihu viewpoint.
    FIRST VIEWPORT: Centered login card, visible demo credentials, geographic context around it.
    FORM: User-supplied centered-card login reference; established product extension.
    FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md -->
    <div class="login-geography" aria-hidden="true">
      <img :src="worldLand" alt="" /><svg viewBox="0 0 360 180">
        <path d="M301 59 Q180 0 62 56" />
        <path d="M301 59 Q245 15 193 38" />
        <circle cx="301" cy="59" r="1.2" />
        <circle cx="62" cy="56" r="1.2" />
        <circle cx="193" cy="38" r="1" /></svg
      ><span class="market-china">中国 · 品牌出发地</span
      ><span class="market-us">美国市场 · US</span><span class="market-de">欧洲市场 · DE</span>
    </div>
    <header class="login-top">
      <NuxtLink to="/" class="login-brand"
        ><Compass :size="24" />CrossPilot<span>出海卖点验证</span></NuxtLink
      ><NuxtLink to="/workspace?demo=1">先看演示 <ArrowUpRight :size="15" /></NuxtLink>
    </header>
    <div class="login-main">
      <section class="login-card" aria-labelledby="login-heading">
        <div class="login-emblem"><Compass :size="31" /></div>
        <h1 id="login-heading">登录出海工作台</h1>
        <p class="login-intro">从知乎的一条观点，<br />走向海外消费者的真实反馈。</p>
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
            ><button type="button" :disabled="busy || !hydrated" @click="fillDemo">一键填入</button>
          </div>
          <p>用户名 <code>demo</code></p>
          <p>密码 <code>CrossPilot2026!</code></p>
          <small
            >可体验真实结果回看、知乎检索与评论导入分析。真实 AI 共享体验额度为每日 3
            次，已保存结果可随时查看。</small
          >
        </div>
        <details class="login-owner">
          <summary>我是项目所有者</summary>
          <p>用户名使用 <code>owner</code>，密码使用原网站访问码。所有者保留原有接口权限。</p>
        </details>
      </section>
      <p class="login-tagline"><Globe2 :size="17" />中国的好想法，值得听见世界的回答。</p>
    </div>
    <footer class="login-footer">
      <span><Ship :size="16" />CrossPilot · 为出海决策寻找依据</span
      ><span>知乎讨论 → 消费者证据 → 下一步验证</span>
    </footer>
  </div>
</template>
