<script setup lang="ts">
import { FlaskConical, Menu, X, ChevronRight } from 'lucide-vue-next'
import { setLiveAccessCode } from '~/services/api'
const route = useRoute()
const compact = computed(() => route.path === '/embed')
const loginPage = computed(() => route.path === '/login')
const demoPage = computed(() => route.path === '/demo')
const auth = useBrowserAuth()
const headerReady = ref(false)
const signingOut = ref(false)
onMounted(() => {
  headerReady.value = true
  void auth.refresh()
})
async function signOut() {
  if (signingOut.value) return
  signingOut.value = true
  try {
    await auth.logout()
    setLiveAccessCode('')
    await navigateTo('/login')
  } finally {
    signingOut.value = false
  }
}
const menu = ref(false)
const links = [
  { to: '/legacy-workspace', label: '研究工作台' },
  { to: '/projects', label: '我的研究' },
  { to: '/research', label: '资料库' },
]
watch(
  () => route.path,
  () => (menu.value = false),
)
</script>
<template>
  <div
    :class="[
      'app-shell',
      {
        'kanshan-home-shell': !compact && !loginPage,
        'research-theme': true,
      },
    ]"
  >
    <header v-if="!compact && !loginPage && !demoPage" class="app-header">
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
          >{{ route.path === '/workspace' ? '研究工作台' : '知乎观点 · 海外验证' }}</span
        >
        <div class="account-controls">
          <template v-if="auth.session.value.authenticated"
            ><span>{{ auth.session.value.role === 'demo' ? '测试空间' : '所有者' }}</span
            ><button :disabled="!headerReady || signingOut" @click="signOut">退出</button></template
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
    <main
      :class="
        demoPage
          ? 'demo-shell'
          : loginPage
            ? 'login-shell'
            : compact
              ? 'compact-shell'
              : 'main-shell'
      "
    >
      <NuxtPage :page-key="(pageRoute) => pageRoute.fullPath" />
    </main>
    <footer v-if="!compact && !loginPage && !demoPage" class="global-footer">
      <NuxtLink to="/" class="footer-brand"><BrandMark />看山出海</NuxtLink
      ><span>以证据为起点，以验证为下一步。</span
      ><span class="footer-note"><FlaskConical :size="13" />看山出海 · 以真实来源验证想法</span>
    </footer>
  </div>
</template>
