import tailwindcss from '@tailwindcss/vite'

export default defineNuxtConfig({
  compatibilityDate: '2026-11-20',
  devtools: { enabled: false },
  runtimeConfig: { apiBase: 'http://127.0.0.1:8000' },
  routeRules: {
    '/legacy-workspace': { redirect: '/workspace' },
    '/legacy-overview': { redirect: '/workspace' },
    '/login': { redirect: '/workspace' },
    '/projects': { redirect: '/reports' },
    '/research': { redirect: '/workspace' },
    '/zhihu': { redirect: '/workspace' },
    '/embed': { redirect: '/workspace' },
    '/demo': { redirect: '/workspace' },
    '/demo-video': { redirect: '/workspace' },
  },
  css: [
    '~/assets/css/main.css',
    '~/assets/css/zhihu.css',
    '~/assets/css/login.css',
    '~/assets/css/kanshan.css',
    '~/assets/css/research-console.css',
    '~/assets/css/unified-theme.css',
    '~/assets/css/research-flow.css',
    '~/assets/css/shangtan.css',
  ],
  vite: { plugins: [tailwindcss()], optimizeDeps: { include: ['lucide-vue-next'] } },
  app: {
    head: {
      title: '商探AI · 跨境电商商业决策助手',
      htmlAttrs: { lang: 'zh-CN' },
      meta: [
        {
          name: 'description',
          content: '从消费者评论中找到差异化机会，让每个商业判断都有证据。',
        },
      ],
    },
  },
})
