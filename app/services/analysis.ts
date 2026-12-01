import type { Product, Hypothesis, AnalysisResult } from '../types'
import { demoProduct, demoHypotheses, demoResults } from '../data/demo'
export interface AnalysisService {
  analyze(product: Product, hypotheses: Hypothesis[]): Promise<AnalysisResult[]>
}
export function matchesDemo(product: Product, hypotheses: Hypothesis[]) {
  return (
    (Object.keys(demoProduct) as (keyof Product)[]).every(
      (key) => product[key].trim() === demoProduct[key],
    ) &&
    hypotheses.every((h) =>
      demoHypotheses.some((d) => d.id === h.id && d.text === h.text.trim()),
    ) &&
    hypotheses.length >= 1
  )
}
export class UnsupportedDemoError extends Error {
  constructor() {
    super('当前演示模式尚不支持真实分析：只能使用预设案例。自定义商品或卖点请保留输入并切换真实分析，再填写 Amazon 商品来源。')
  }
}
export const mockAnalysisService: AnalysisService = {
  async analyze(product, hypotheses) {
    if (!matchesDemo(product, hypotheses)) throw new UnsupportedDemoError()
    await new Promise((resolve) => setTimeout(resolve, 1800))
    return structuredClone(
      demoResults.filter((r) => hypotheses.some((h) => h.id === r.hypothesisId)),
    )
  },
}
