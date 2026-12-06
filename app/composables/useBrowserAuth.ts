export interface BrowserSession {
  authenticated: boolean
  role: 'demo' | 'owner' | null
  username: string | null
  demo_model_daily_limit: number
  demo_model_remaining: number
  demo_collection_daily_limit?: number
  demo_collection_remaining?: number
}
const anonymous = (): BrowserSession => ({
  authenticated: false,
  role: null,
  username: null,
  demo_model_daily_limit: 3,
  demo_model_remaining: 3,
})
export function useBrowserAuth() {
  const sessionFetch = import.meta.server ? useRequestFetch() : $fetch
  const session = useState<BrowserSession>('browser-session', anonymous)
  const revision = useState<number>('browser-session-revision', () => 0)
  async function refresh() {
    const started = revision.value
    try {
      const value = await sessionFetch<BrowserSession>('/api/session', { timeout: 5000 })
      if (started === revision.value) session.value = value
    } catch {
      if (started === revision.value) session.value = anonymous()
    }
  }
  async function login(username: string, password: string) {
    revision.value++
    session.value = await $fetch<BrowserSession>('/api/session/login', {
      method: 'POST',
      body: { username, password },
      timeout: 15000,
    })
  }
  async function logout() {
    revision.value++
    await $fetch('/api/session/logout', { method: 'POST', timeout: 10000 })
    session.value = anonymous()
  }
  return { session, refresh, login, logout }
}
