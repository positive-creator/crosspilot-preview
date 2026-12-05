import type { Product, Hypothesis, AnalysisResult, Evidence } from '../../app/types'
export const demoProduct: Product = {
  name: '旅行收纳包',
  description: '适用于短途出行的轻量旅行收纳包，提供大容量与多隔层设计，帮助整理衣物和随身物品。',
  market: '海外英文电商市场',
  category: '旅行与收纳',
  channel: '跨境电商平台',
}
export const demoHypotheses: Hypothesis[] = [
  { id: 'capacity', text: '容量越大越好', scenario: 'supported' },
  { id: 'compartments', text: '隔层越多越好', scenario: 'conflict' },
  { id: 'price', text: '价格越便宜越有吸引力', scenario: 'insufficient' },
]
const evidence = (
  id: string,
  original: string,
  translation: string,
  judgment: Evidence['judgment'],
  sample: string,
): Evidence => ({
  id,
  original,
  translation,
  judgment,
  sample,
  source: '消费者评论 · 模拟示例',
  link: { recordId: `MOCK-${id}` },
  date: '2026-11-01（模拟日期）',
  language: '英语（地区未知）',
  level: 'L1',
  simulated: true,
})
export const demoResults: AnalysisResult[] = [
  {
    hypothesisId: 'capacity',
    status: 'supported',
    summary: '消费者需要装得下，也需要拿得动。',
    explanation:
      '演示样本中出现对容量的正向反馈，但实际需求与出行时长、行李尺寸有关。“容量实用”可能成立，“越大越好”仍未得到充分验证。',
    evidence: [
      evidence(
        'CAP-01',
        'It fits everything I need for a weekend trip, without taking up the whole suitcase.',
        '周末出行需要的东西都能装下，也不会占满整个行李箱。',
        'support',
        '2 条预设模拟评论之一；短途出行情境',
      ),
      evidence(
        'CAP-02',
        'I like the extra room, as long as the bag stays lightweight and easy to pack.',
        '我喜欢多一点空间，前提是包仍然轻便、容易装进行李箱。',
        'support',
        '2 条预设模拟评论之一；轻量收纳情境',
      ),
    ],
    gaps: [
      '缺少不同旅行天数与行李尺寸下的容量偏好。',
      '模拟评论不构成消费者研究结论，需补充真实样本。',
    ],
    experiment: {
      questions: [
        '你通常会带多少天的衣物出行？',
        '选择收纳包时，你如何权衡容量与重量？',
        '最近一次收纳空间不够的具体场景是什么？',
      ],
      a: '周末行装，一包刚刚好。',
      b: '更多容量，装下更多旅行可能。',
      actions: [
        '访谈 5–8 位短途旅行消费者，记录实际行李清单。',
        '用相同素材测试两组容量文案，保持价格与受众一致。',
        '对比点击与购买意向，同时询问体积顾虑。',
      ],
    },
  },
  {
    hypothesisId: 'compartments',
    status: 'conflict',
    summary: '有人喜欢分区，也有人只想快速取物。',
    explanation:
      '模拟示例展示相反需求：分区让小物品更有秩序，但过多隔层会占用空间、增加查找成本。应按收纳习惯验证，而非直接增加隔层数量。',
    evidence: [
      evidence(
        'DIV-01',
        'The separate pockets keep my cables and toiletries organized. I can find everything easily.',
        '独立口袋让我能把线材和洗漱用品分开，找东西很方便。',
        'support',
        '支持观点：1 条预设模拟评论',
      ),
      evidence(
        'DIV-02',
        'Too many small compartments. I would rather have one open space for bulky items.',
        '小隔层太多了。我更希望有一个开放的大空间来装体积较大的物品。',
        'oppose',
        '反对观点：1 条预设模拟评论',
      ),
    ],
    gaps: ['缺少同一消费群体对不同隔层方案的对比。', '尚未区分数码物品、衣物和洗漱用品使用场景。'],
    experiment: {
      questions: [
        '你会把哪些物品放进独立隔层？',
        '你最近一次找不到包内物品是什么时候？',
        '你更喜欢固定分区还是可调节的开放空间？为什么？',
      ],
      a: '分区有序，每件物品各就各位。',
      b: '灵活大空间，按你的习惯收纳。',
      actions: [
        '制作多隔层与开放空间两种简易原型。',
        '让同一组用户完成装包和取物任务。',
        '记录取物时间、空间利用情况与主观偏好。',
      ],
    },
  },
  {
    hypothesisId: 'price',
    status: 'insufficient',
    summary: '缺少价格对照，当前无法判断。',
    explanation:
      '现有演示资料没有成交价格、竞品价格或支付意愿数据，无法推断低价是否更有吸引力。应先明确价格区间与质量预期，再测试价格敏感度。',
    evidence: [],
    gaps: [
      '缺少目标渠道的真实价格区间与竞品对照。',
      '缺少消费者支付意愿和质量信任反馈。',
      '缺少控制产品、受众与素材变量的价格测试。',
    ],
    experiment: {
      questions: [
        '你最近购买同类收纳包花了多少钱？',
        '什么价格会让你怀疑它的质量？',
        '什么改进会让你愿意多支付一些？',
      ],
      a: '实用收纳，让每一分预算都值得。',
      b: '可靠做工，陪伴每一次出行。',
      actions: [
        '收集目标渠道同类商品的价格与规格。',
        '访谈目标消费者的支付意愿及质量顾虑。',
        '先测试价值表达，再开展受控价格实验。',
      ],
    },
  },
]
