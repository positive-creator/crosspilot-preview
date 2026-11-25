import tailwindcss from '@tailwindcss/vite'

export default defineNuxtConfig({
  compatibilityDate: '2026-11-20',
  devtools: { enabled: false },
  runtimeConfig: { apiBase: 'http://127.0.0.1:8000' },
  css: ['~/assets/css/main.css'],
  vite: { plugins: [tailwindcss()], optimizeDeps: { include: ['lucide-vue-next'] } },
  app: {
    head: {
      title: 'CrossPilot · 跨境消费者认知差验证',
      htmlAttrs: { lang: 'zh-CN' },
      meta: [
        {
          name: 'description',
          content: '用证据检验出海卖点，识别认知差异，制定下一步市场验证计划。',
        },
      ],
    },
  },
})
