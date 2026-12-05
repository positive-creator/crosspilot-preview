import type { Project } from '../types'
const KEY = 'crosspilot.projects.v1'
const record = (v: unknown): v is Record<string, any> =>
  v !== null && typeof v === 'object' && !Array.isArray(v)
const strings = (v: unknown): v is string[] =>
  Array.isArray(v) && v.every((x) => typeof x === 'string')
function validProject(p: unknown): p is Project {
  if (
    !record(p) ||
    typeof p.id !== 'string' ||
    typeof p.name !== 'string' ||
    typeof p.createdAt !== 'string' ||
    !Number.isFinite(Date.parse(p.createdAt)) ||
    !record(p.product)
  )
    return false
  if (
    !['name', 'description', 'market', 'category', 'channel'].every(
      (key) => typeof p.product[key] === 'string',
    )
  )
    return false
  if (
    !Array.isArray(p.hypotheses) ||
    !p.hypotheses.length ||
    !p.hypotheses.every(
      (h: unknown) => record(h) && typeof h.id === 'string' && typeof h.text === 'string',
    )
  )
    return false
  if (!Array.isArray(p.results)) return false
  return p.results.every(
    (r: unknown) =>
      record(r) &&
      typeof r.hypothesisId === 'string' &&
      ['supported', 'refuted', 'conflict', 'insufficient'].includes(r.status) &&
      typeof r.summary === 'string' &&
      typeof r.explanation === 'string' &&
      strings(r.gaps) &&
      record(r.experiment) &&
      strings(r.experiment.questions) &&
      strings(r.experiment.actions) &&
      typeof r.experiment.a === 'string' &&
      typeof r.experiment.b === 'string' &&
      Array.isArray(r.evidence) &&
      r.evidence.every(
        (e: unknown) =>
          record(e) &&
          ['id', 'original', 'source', 'date', 'language', 'sample'].every(
            (key) => typeof e[key] === 'string',
          ) &&
          ['L1', 'L2', 'L3'].includes(e.level) &&
          ['support', 'oppose', 'neutral', 'irrelevant'].includes(e.judgment) &&
          typeof e.simulated === 'boolean' &&
          record(e.link) &&
          (e.link.url === undefined ||
            (typeof e.link.url === 'string' && /^https?:\/\//i.test(e.link.url))),
      ),
  )
}
export function readProjects(): Project[] {
  let raw: string | null
  try {
    raw = localStorage.getItem(KEY)
  } catch {
    throw new Error('无法访问本地存储，请检查浏览器的存储权限后重试。')
  }
  if (!raw) return []
  let parsed: unknown
  try {
    parsed = JSON.parse(raw)
  } catch {
    throw new Error('本地项目记录无法解析，请清除损坏记录后重试。')
  }
  if (!Array.isArray(parsed) || !parsed.every(validProject))
    throw new Error('本地项目记录格式异常，请清除损坏记录后重试。')
  const real = (parsed as Project[]).filter(
    (p) =>
      p.mode === 'live' &&
      p.results.every((r) => r.mode === 'live' && r.evidence.every((e) => !e.simulated)),
  )
  if (real.length !== parsed.length) localStorage.setItem(KEY, JSON.stringify(real))
  return real
}
export function saveProject(project: Project) {
  if (
    project.mode !== 'live' ||
    project.results.some((r) => r.mode !== 'live' || r.evidence.some((e) => e.simulated))
  )
    throw new Error('只能保存真实来源的分析项目。')
  const projects = readProjects()
  localStorage.setItem(
    KEY,
    JSON.stringify([project, ...projects.filter((p) => p.id !== project.id)].slice(0, 50)),
  )
}
export function clearProjects() {
  localStorage.removeItem(KEY)
}
