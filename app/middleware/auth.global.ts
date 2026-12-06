export default defineNuxtRouteMiddleware(async (to) => {
  const auth = useBrowserAuth()
  await auth.refresh()
  if (to.path === '/login') {
    if (auth.session.value.authenticated) {
      const next = to.query.next
      return navigateTo(
        typeof next === 'string' &&
          /^\/(?:workspace|zhihu|projects|research)?(?:[?][^\\]*)?$/.test(next)
          ? next
          : '/',
      )
    }
    return
  }
  if (!auth.session.value.authenticated)
    return navigateTo({ path: '/login', query: to.fullPath === '/' ? {} : { next: to.fullPath } })
})
