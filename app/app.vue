<script setup lang="ts">
import { FlaskConical, Menu, X, ChevronRight } from 'lucide-vue-next'
import { setLiveAccessCode } from '~/services/api'
const route = useRoute()
const compact = computed(() => route.path === '/embed')
const loginPage = computed(() => route.path === '/login')
const auth = useBrowserAuth()
onMounted(() => {
  void auth.refresh()
})
async function signOut() {
  await auth.logout()
  setLiveAccessCode('')
  await navigateTo('/login')
}
const analysisMode = useState<'demo' | 'live'>('analysis-mode', () => 'live')
const menu = ref(false)
const links = [
  { to: '/', label: '产品概览' },
  { to: '/zhihu', label: '知乎观点入口' },
  { to: '/workspace', label: '卖点验证工作台' },
  { to: '/research', label: '中文经验与监管资料' },
  { to: '/projects', label: '历史验证项目' },
]
watch(
  () => route.path,
  () => (menu.value = false),
)
</script>
<template>
  <div :class="['app-shell', { 'kanshan-home-shell': route.path === '/' }]">
    <header v-if="!compact && !loginPage" class="app-header">
      <NuxtLink to="/" class="brand" aria-label="看山出海 首页"
        ><span class="brand-symbol"><BrandMark /></span><span>看山出海</span></NuxtLink
      >
      <nav class="desktop-navigation" aria-label="主导航">
        <NuxtLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          :class="{ active: route.path === link.to }"
          :aria-current="route.path === link.to ? 'page' : undefined"
          >{{ link.label }}</NuxtLink
        >
      </nav>
      <div class="header-tools">
        <span class="demo-badge"
          ><span class="demo-dot"></span
          >{{
            route.path === '/'
              ? '知乎观点 · 海外验证'
              : route.path === '/zhihu'
                ? '知乎观点 · 多源验证'
                : route.path === '/research'
                  ? '历史资料 · 离线快照'
                  : analysisMode === 'live' && route.path === '/workspace'
                    ? '真实接口模式'
                    : '演示模式 · Mock 数据'
          }}</span
        >
        <div class="account-controls">
          <template v-if="auth.session.value.authenticated"
            ><span>{{ auth.session.value.role === 'demo' ? '测试空间' : '所有者' }}</span
            ><button @click="signOut">退出</button></template
          ><NuxtLink
            v-else
            class="account-login"
            :to="`/login?next=${encodeURIComponent(route.path === '/workspace' ? '/workspace' : '/zhihu')}`"
            >登录</NuxtLink
          >
        </div>
        <button
          class="icon-button mobile-menu"
          :aria-label="menu ? '关闭导航' : '打开导航'"
          :aria-expanded="menu"
          @click="menu = !menu"
        >
          <X v-if="menu" :size="20" /><Menu v-else :size="20" />
        </button>
      </div>
    </header>
    <nav v-if="menu && !compact" class="mobile-navigation" aria-label="手机主导航">
      <NuxtLink
        v-for="link in links"
        :key="link.to"
        :to="link.to"
        :class="{ active: route.path === link.to }"
        :aria-current="route.path === link.to ? 'page' : undefined"
        >{{ link.label }}<ChevronRight :size="16"
      /></NuxtLink>
    </nav>
    <main :class="loginPage ? 'login-shell' : compact ? 'compact-shell' : 'main-shell'">
      <NuxtPage />
    </main>
    <footer v-if="!compact && !loginPage" class="global-footer">
      <NuxtLink to="/" class="footer-brand"><BrandMark />看山出海</NuxtLink
      ><span>以证据为起点，以验证为下一步。</span
      ><span class="footer-note"><FlaskConical :size="13" />黑客松 MVP · 你的本地研究空间</span>
    </footer>
  </div>
</template>
