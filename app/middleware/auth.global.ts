export default defineNuxtRouteMiddleware(async (to) => {
  if (to.path === '/workspace' && ['project', 'task', 'judge', 'new'].some((k) => to.query[k]))
    return navigateTo({ path: '/legacy-workspace', query: to.query })
  // Shangtan uses a separate, server-issued anonymous cookie for its public trial.
  if (['/', '/workspace', '/reports'].includes(to.path)) return
  // The film is a public introduction; research and data routes stay protected.
  if (to.path === '/demo') return
  const auth = useBrowserAuth()
  await auth.refresh()
  if (to.path === '/login') {
    if (auth.session.value.authenticated) {
      const next = to.query.next
      return navigateTo(
        typeof next === 'string' &&
          /^\/(?:workspace|legacy-workspace|legacy-overview|zhihu|projects|research)?(?:[?][^\\]*)?$/.test(
            next,
          )
          ? next
          : '/',
      )
    }
    return
  }
  if (!auth.session.value.authenticated)
    return navigateTo({ path: '/login', query: to.fullPath === '/' ? {} : { next: to.fullPath } })
})
