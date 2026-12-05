export default defineNuxtRouteMiddleware(async (to) => {
  const auth = useBrowserAuth()
  await auth.refresh()
  if (to.path === '/login') {
    if (auth.session.value.authenticated) return navigateTo('/')
    return
  }
  if (!auth.session.value.authenticated)
    return navigateTo({ path: '/login', query: to.fullPath === '/' ? {} : { next: to.fullPath } })
})
