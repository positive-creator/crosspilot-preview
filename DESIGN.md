---
name: 商探 AI 与看山出海兼容研究
description: 沿用深蓝与银蓝的证据阅读系统，公开商探报告与登录后的原研究入口各保留清楚边界。
colors:
  research-canvas: "#081424"
  research-paper: "#102238"
  research-ink: "#e5edf8"
  research-muted: "#adbed2"
  research-line: "#293e57"
  voyage-navy: "#0b2035"
  navigation-navy: "#071827"
  silver-blue: "#a9c9ef"
  silver-blue-hover: "#c4dcf7"
  voyage-ink: "#09213b"
  login-navy: "#081424"
  login-card: "#102238"
  primary: "#a9c9ef"
  primary-deep: "#c4dcf7"
  ink: "#e5edf8"
  muted: "#adbed2"
  secondary-text: "#adbed2"
  canvas: "#081424"
  paper: "#102238"
  line: "#293e57"
  support: "#287252"
  support-surface: "#edf6ef"
  conflict: "#a36826"
  conflict-surface: "#faf2e6"
  insufficient: "#6a7084"
  insufficient-surface: "#eff0f6"
  refuted: "#973b3b"
  refuted-surface: "#fceeee"
  shangtan-action: "#b4d5f5"
  shangtan-action-hover: "#d0e5fa"
  shangtan-report: "#0d1d30"
  shangtan-context: "#142c44"
  shangtan-quote: "#13273e"
  shangtan-tag: "#1d3651"
  shangtan-tag-ink: "#c0d9f3"
  shangtan-field: "#0b1b2d"
  shangtan-field-line: "#455e7a"
  shangtan-focus: "#c2defb"
typography:
  display:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "clamp(38px, 4.1vw, 62px)"
    fontWeight: 650
    lineHeight: 1.32
    letterSpacing: "-0.025em"
  headline:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "29px"
    fontWeight: 600
    lineHeight: 1.5
  finding:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "20px"
    fontWeight: 550
    lineHeight: 1.65
    letterSpacing: "-0.3px"
  title:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.5
  body:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.65
  task:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.8
  evidence:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.9
  metadata:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.65
  workspace-headline:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "28px"
    fontWeight: 650
    lineHeight: 1.4
    letterSpacing: "-0.02em"
  workspace-section:
    fontFamily: "Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
    fontSize: "20px"
    fontWeight: 650
    lineHeight: 1.5
rounded:
  label: "4px"
  field: "6px"
  control: "7px"
  evidence: "10px"
  surface: "12px"
spacing:
  compact: "8px"
  related: "12px"
  group: "16px"
  panel: "20px"
  section: "24px"
components:
  shangtan-button-primary:
    backgroundColor: "{colors.shangtan-action}"
    textColor: "{colors.voyage-ink}"
    rounded: "{rounded.field}"
    padding: "11px 16px"
  shangtan-button-primary-hover:
    backgroundColor: "{colors.shangtan-action-hover}"
  shangtan-input:
    backgroundColor: "{colors.shangtan-field}"
    textColor: "{colors.ink}"
    rounded: "{rounded.field}"
    padding: "10px 11px"
  shangtan-tag:
    backgroundColor: "{colors.shangtan-tag}"
    textColor: "{colors.shangtan-tag-ink}"
    rounded: "{rounded.label}"
    padding: "3px 7px"
  shangtan-report-panel:
    backgroundColor: "{colors.shangtan-report}"
    textColor: "{colors.ink}"
    rounded: "{rounded.surface}"
    padding: "28px 30px"
  research-panel:
    backgroundColor: "{colors.research-paper}"
    textColor: "{colors.research-ink}"
    rounded: "14px"
    padding: "26px"
  button-voyage:
    backgroundColor: "{colors.silver-blue}"
    textColor: "{colors.voyage-ink}"
    rounded: "{rounded.control}"
    padding: "11px 18px"
  button-voyage-hover:
    backgroundColor: "{colors.silver-blue-hover}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.voyage-ink}"
    rounded: "{rounded.control}"
    padding: "11px 18px"
  button-primary-hover:
    backgroundColor: "{colors.primary-deep}"
  button-secondary:
    backgroundColor: "{colors.paper}"
    textColor: "#465361"
    rounded: "{rounded.control}"
    padding: "11px 18px"
  input:
    backgroundColor: "{colors.paper}"
    textColor: "#3f4c58"
    rounded: "{rounded.field}"
    padding: "9px 10px"
  status-supported:
    backgroundColor: "{colors.support-surface}"
    textColor: "{colors.support}"
    rounded: "{rounded.label}"
    padding: "4px 7px"
  status-conflict:
    backgroundColor: "{colors.conflict-surface}"
    textColor: "{colors.conflict}"
    rounded: "{rounded.label}"
    padding: "4px 7px"
  status-insufficient:
    backgroundColor: "{colors.insufficient-surface}"
    textColor: "{colors.insufficient}"
    rounded: "{rounded.label}"
    padding: "4px 7px"
  status-refuted:
    backgroundColor: "{colors.refuted-surface}"
    textColor: "{colors.refuted}"
    rounded: "{rounded.label}"
    padding: "4px 7px"
  evidence-card:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.evidence}"
    padding: "16px"
---

# Design System: 商探 AI 与看山出海兼容研究

## Overview

**Creative North Star: "判断与证据相邻"**

商探 AI 在既有看山出海的深蓝与银蓝系统内增加公开分析工作台和报告历史，不更换视觉世界。深蓝画布、分层阅读面与浅银正文连接商品资料、样本观察、原文和下一步验证动作；商探入口使用线性指南针标识，兼容研究入口继续保留山浪标识与山海图像。

本分支的 `/workspace`、`/reports` 为公开商探体验，`/legacy-workspace`、`/legacy-overview` 及原资料路由保留登录后的研究语言。两套入口共享阅读对比和证据可追溯原则，但导航、流程和会话语义不能混用。合成示例、用户导入、本地规则、真实 AI 与模拟交易分别用就地文字说明，不靠颜色或品牌名暗示已验证能力。

兼容研究工作台以一个项目完成“找观点 → 确认问题 → 对照证据 → 形成讨论”。默认一个问题，原观点与当前任务相邻，更多设置逐步展开；该原研究流程不以示例填充真实记录。商探合成体验独立标注，页面打开和报告回看均不自动调用模型。

2026-12-06 更新：首页采用用户附件确定的深蓝左文右图构图，独立生成山海货轮视觉，不复制附件素材；登录与全局标识同步更名「看山出海」。品牌画面不代表真实地点、航线或运营成绩，工作台的证据状态与阅读规则保留。

2026-12-01 更新：保留中性浅色与青绿身份，调整首页为左侧问题标题、右侧说明与操作的非对称布局，简化预览引文分隔，提高小字可读性，并补齐移动端堆叠、工作台资料入口和当前页导航语义。方法参考 [oiloil《AI UI 设计工作流》](https://www.oiloil.org/articles/ai-ui-design-workflow)（作者于 2026-09-18 发布的 Bilibili BV1nbe16SESV 配套文字版）；参考范围为该文字版，未据此声称已完整观看视频。

**Key Characteristics:**
- 全站采用深蓝画布、分层面板与银蓝操作，来源阅读不设浅色例外。
- 原研究的真实项目与空态明确；商探合成示例单独标注，不填补真实数据缺口。
- 商探采用三步数据到报告流程，兼容研究保留四步单项目流程，导航和当前状态不混淆。
- 发现可以定位到引用，原文和来源信息可继续展开。
- 支持、反对占优、冲突、不足均为明确的研究状态。

## Colors

全站使用统一深蓝画布、分层面板、浅色正文和银蓝操作。深色证据状态采用可读浅色标签与低饱和深底。

### Primary
- **商探银蓝操作**：公开工作台主动作与当前步骤；使用单独的 `shangtan-action` 与悬停令牌，保留既有银蓝色系。
- **银蓝操作**：主要按钮、引用与选择入口；悬停提高亮度，按钮采用深蓝文字。

### Secondary
- **山海深蓝 / 导航深蓝**：首页主视觉与首页导航、页脚的连续背景，限定于品牌入口。
- **银蓝**：首页主要操作与品牌强调，深色文字保证按钮可读；登录使用同色系浅蓝。
- **登录深蓝 / 卡片深蓝**：登录外壳与居中表单层次。

### Neutral
- **商探报告 / 上下文 / 引文阅读面**：以相邻深蓝色阶组织连续报告、边界说明和原文，不用抬升阴影制造证据权威。
- **统一深蓝画布 / 面板**：所有路由的背景层级，配浅色正文、辅助银灰与深蓝细分隔；`research-theme` 全路由启用。
- **浅银正文**：主标题、发现、引文、访谈和行动正文。
- **中性次级灰**：分析说明、来源信息、界面帮助与历史元数据。
- **深蓝来源阅读面**：知乎和参考资料的列表、来源说明、空态与草稿面板。
- **细灰分隔**：栏位、区块、来源与列表的安静结构。

### Semantic states
- **支持绿**：有一定证据支持；不承诺已验证卖点成立。
- **冲突琥珀**：需对照的相反观点。
- **不足蓝灰**：资料尚不能支持判断，不作为系统错误红色呈现。
- **反对红**：本批样本反对占优，独立于观点并存的冲突状态；完整标签限定结论的样本范围。

**The 语义可读 Rule.** 状态同时保留图标、中文标签和语义色，不用色彩代替判断文字。

## Typography

**Display Font / Body Font:** Segoe UI、PingFang SC、Microsoft YaHei 与系统无衬线回退；不依赖外部字体下载。

正文以浅银色保持深蓝背景上的稳定阅读，标题靠字号和字重建立层级。首页深蓝区域标题使用近白色，手机为（40px），业务页标题缩小（25px）；这些断点值属于对应表面，不替代全局正文。

### Hierarchy
- **Display**：首页左对齐、近白色的两行品牌主张，与右侧山海图形成主次。
- **Headline**：业务页标题，位于项目上下文下方。
- **Finding**：当前假设的分析发现，紧邻引用入口。
- **Title**：面板与验证计划区块标题。
- **Body / Task**：全局正文与紧凑的分析、访谈、文案内容。手机问题、文案与行动提升到（14px）。
- **Evidence**：中文摘录，宽松行高；紧凑桌面缩为（14px），手机恢复原层级。
- **Metadata**：证据编号、语言、来源、日期和记录详情以（12px）为主，研究面板局部提示为（11px），不作为正文样式。

商探任务页使用工作台标题与区块标题层级，窄屏标题回落为（24px）；正文仍沿用系统无衬线栈。主题计数与百分比使用等宽数字，事实、推断和待验证动作以文字层级区分，不用大号数字替代证据。局部编号和短状态不是新的全局正文标准。

参考资料页的来源层级、语言、日期、样本与摘录提示使用可读的元数据字号（12px）；层级为浅银蓝，日期与样本为辅助银灰。它们承担来源判断，不沿用工作台局部微标签字号。

**The 正文优先 Rule.** 发现、引文与行动保持浅色可读，来源信息分层呈现但不省略。

## Layout

兼容研究导航为深蓝水平顶部栏，研究主题高度（72px）。激活项以浅色字重和底部银蓝细线标识，并通过 `aria-current="page"` 表达当前页面。手机隐藏桌面导航，使用菜单展开全宽导航区域。

兼容研究的四步工作台最大宽度（1280px）。找观点以居中来源区聚焦选择；确认问题左侧原观点（270px）、右侧单问题与目标市场，后续保持上下文栏与主面板（28px）间距。对照证据集中商品与真实评论输入，形成讨论以证据、计划、讨论三页签组织。

兼容研究总览最大宽度（1440px），桌面主介绍与山海图为（1fr / 1.05fr）两列，下方为实际近期项目或空态、来源说明及真实服务状态；手机改为单列，图片高度（225px），不提供模拟预览。

手机（760px及以下）保留四步导航，上下文与主面板单列，来源和设置折叠，形成讨论保留三个结果页签；长引文自然换行，历史表格在自身容器滚动。

2026-12-07 手机细化：上下文默认折叠，仅保留标题、至多两行当前问题及目标市场；通过带 `aria-expanded` 的“来源与详情”展开原文和设置。评委说明只保留一行主张，隐藏重复副说明，优先露出问题编辑或验证操作；深蓝画布与银蓝操作保持不变。独立收尾评审通过，手机上下文过长问题已 resolved。

资料在分析后可折叠，假设选择仍可见。关联引用会返回相关证据列表、定位并聚焦证据卡，同时展开原文。卡片允许自然增高，元数据支持换行。

`/research` 沿用全局导航和统一深蓝阅读表面，内容容器最大宽度（1240px）。桌面将中文 L2 经验与德国 L3 监管资料分为两列，列间距（40px）；手机（760px及以下）按中文经验、监管资料顺序堆叠。页首依次为标题、资料用途边界、关键词检索，来源与核验限制贴近相应资料组。

商探公开工作台容器最大宽度（1376px），桌面为商品输入与连续报告两栏，栏间距（28px）。报告主体保持文档式段落与主题分隔，不将每个判断拆成等尺寸营销卡片。历史报告回看使用实际报告摘要，不能再放可编辑但空白的示例表单。

商探在（1100px及以下）收紧两栏间距和页面留白，在（800px及以下）改为单列；三步导航保持同层可见。历史报告在手机隐藏重复的左侧摘要，优先露出报告本体；新分析完成后定位报告，仍可返回数据输入。手机导航保留横向文字入口，不套用兼容研究的折叠菜单。

**The 证据主区 Rule.** 重排与折叠可以压缩导航和资料，不能挤掉发现、证据与下一步计划。

## Elevation & Depth

全站默认平面，靠深蓝面板、细边框与色阶分区；来源页以相同色系保持文档式阅读。主按钮不加抬升阴影。兼容首页图像窗口以柔影从深蓝背景分离，小范围选择控件保留轻影。

### Shadow Vocabulary
- **山海图像窗口**（`0 24px 54px #020f1b70`）：只用于首页品牌主视觉窗口。
- **首页预览柔影**（`0 20px 45px -25px #2b4c2125`）：帮助真实产品预览从首页留白中分离。
- **模式选项轻影**（`0 1px 3px #20322912`）：只承载选中项的轻微层次。

**The 平面任务 Rule.** 证据卡、访谈和行动区不叠加装饰阴影。

## Shapes

标签、字段、按钮、证据卡和研究外壳按层级使用轻微递增圆角。证据卡用细边框，定位态改变边框与极浅背景；不使用夸张描边或悬浮变形。图标延续 Lucide 的细线条，圆形用于头像、加载与状态点。

兼容研究品牌标识为（32×32）坐标中的线性山峰与波浪，使用 `currentColor` 跟随所在表面；总览图像与主要面板圆角为（14px），以细边框和色阶形成分区。

## Components

### Public evidence-to-report workspace

商探是原系统内的独立公开表面。输入、连续报告、样本边界和原文引用采用同一深蓝阅读语法；主按钮平面银蓝、深蓝文字，键盘焦点为外置银蓝描边（2px）与间隔（4px）。禁用保留可见动作并降低不透明度（0.48），加载态同时有中文阶段文字；减少动态效果时停止旋转。

三步进度与全局导航分别使用 `aria-current="step"`、`aria-current="page"`。数据入口的示例与上传为明确选中态，不将示例选择画成真实采集成功。正文附近持续显示数据类型、分析模式和样本限制，原文展开开关使用 `aria-expanded`。

主题观察依次呈现名称、样本内提及数与比例、分类限制、可核对的原文；解锁后再显示待验证建议和验证动作。样本比例条仅表示输入数据中的提及率，标签和原文承担解释；不将它绘成市场机会评分。来源与剔除记录用折叠说明，历史列表保留生成时间、样本数与演示解锁状态。

报告解锁为页内确认区，演示价格、交付范围、模拟扣款声明和确认复选在同一操作上下文；不能以真实支付成功态命名演示权益。撤销后恢复免费预览，成功与失败均有文字反馈；失败时聚焦并定位错误，不能把错误留在用户看不到的页面顶部。样例和规则模式的边界必须与内容一起保留在下载报告中。

**The 状态就地说明 Rule.** 合成、导入、规则、AI 和模拟交易均在相关内容或操作旁用完整文字标明，不让颜色、图标或名称替代事实状态。

### Buttons

主按钮是银蓝实底、深蓝文字；次按钮是深蓝底、浅色文字与细边。标准操作使用（13px）字号，小型按钮使用（12px）。颜色过渡（150ms），禁用态降低不透明度（0.48），键盘焦点使用清晰描边（3px）及间隔（3px）。手机图标按钮为（40px）最小热区；原文开关为（44px）。

主题按钮、登录提交与资料操作统一使用银蓝主操作或深蓝次操作。

### Chips

四种分析状态保留图标与完整标签，反对状态显示“本批样本反对占优”。判断支持/反对和证据用途 L1/L2/L3 是不同标签维度。来源类型与缺失信息贴近引文；语义标签不伪装为商业成果。

### Cards / Containers

证据卡优先展示编号、立场与引文，再提供原文开关、来源、语言、日期、样本和可展开记录详情。定位态以克制边框强调。真实来源中的 AI 立场理由另标“AI 推断，需结合原文复核”。

展开原文使用深蓝底（`#081b2d`）与浅色正文（`#dce8f5`），匹配片段以银蓝底（`#a9c9ef`）和深字（`#09213b`）突出，桌面与手机保持同一阅读对比。

可直接验证的真实资料卡展示商品、评论数量、原来源和采集时间；命中缓存就地说明非本次新抓，保留重新调用 AI 与只读回看旧结果的区别。评委流程优先呈现该资料，其他商品检索按需展开，不用无来源内容填充空态。

研究总览项目卡来自本地真实历史；无记录显示创建入口，不能生成占位结果或示例评论。

### Inputs / Fields

输入使用更深蓝背景、浅色文字与蓝灰细边，聚焦使用清楚的银蓝边界。资料字段可收起，数据来源与模式切换保留各自上下文。

找观点使用阅读后复选，最多5条，已选清单跨检索保留且可移除；确认区在每个问题上方显示可编辑核心概括，目标120–300字、最多1200字，自适应多行，并分区呈现主要依据、适用场景、限制与缺口，缺失内容明确写“原文未说明”。原文折叠回看，完整概括与来源关联随后续研究及讨论保留。可主动通过 Qwen 一次整理，失败保留手写，不展示伪摘要；资料来源不等于市场证据。对照证据默认自动搜索并确认商品后获取分析，ASIN入口保留，手动导入放在补充页签；连接与配额按需展开，零评论显示系统状态和保留商品补充入口。

公开体验额度显示动态“今日剩余 N / limit 次”，折叠说明就地解释本站共享日上限、北京时间08:00重置、回看不计次和失败可能占用，不将其标作千问余额；登录页读取同一动态上限。

### Navigation

商探公开导航为分析工作台、我的报告、原研究流程。兼容研究导航为研究工作台、我的研究、资料库；访问兼容研究时未登录先进入登录页，SSR与客户端均检查会话。四步导航使用 `aria-current="step"` 表示当前阶段，与全局导航、结果页签保持不同层级。

兼容评委链接 `/legacy-workspace?judge=1`（旧参数入口自动转入兼容路由） 在登录页提供“评委一键体验”，该入口默认折叠账号密码表单并保留普通登录；合法 next 在已有会话时继续生效。进入后预填真实商品与历史来源，人工候选问题可核对编辑，免去商品及评论录入但不自动提交 AI。

登录入口使用深海蓝背景、银蓝操作与居中用户名/密码卡片，山浪标识和「看山出海」名称与首页统一，公开测试号就地展示；真实陆地轮廓上的路径仅为出海市场示意。首页以观点到证据的路径和登录 CTA 连接该场景，登录后进入研究总览，导航显示角色与退出并隐藏旧访问码字段；研究主题区域采用深蓝分区。

资料库连接 `/research`，我的研究连接 `/projects` 并提供草稿继续入口；新建保留旧草稿，当前名称旁只在保存成功后显示已保存。

旧 `/zhihu` 的新建入口最终转入 `/legacy-workspace?new=1`，来源选择纳入第一步，不保留独立重复入口；紧凑入口仍不暗示官方知乎接入。

知乎入口先检查服务状态，启用时默认实时模式并提示主动检索，未启用时展示历史摘录；页面打开不自动提交实时检索。

### Public film

`/demo` 是无需登录的产品影片入口，沿用深蓝画布、银蓝操作与山浪标识；仅此页面使用独立紧凑页头和页脚，研究入口仍需登录。原生播放器保留键盘操作、可见焦点与四个章节跳转按钮，当前章节以 `aria-pressed` 和银蓝上边线共同表达。影片布局、尺寸与媒体交付属于该表面，记录于 [产品演示页](docs/demo-page.md)，不扩充全局令牌。

### Reference records

检索结果顺序固定为标题、AI观点概括、正文，依据与适用范围折叠呈现；检索后自动批量整理，进入确认问题复用客户端精确内容缓存及服务端逐来源缓存，原文变更后更新概括，失败保留正文并提供重试。

历史资料以分隔线组织连续阅读，先展示L2/L3用途、语言和发布日期，再展示原文摘录、样本量与回源入口。监管摘录明确提示最多300字符、可能截断；缺少原始响应或未经核验的详情链接就地说明。L2/L3独立于消费者支持/反对证据，不将背景资料绘制为偏好结论。

知乎来源列表使用文档式分隔，不再按300字截断，显示 API 返回的全部摘要并明确“未确认是全文”；单份正文在自身容器滚动，来源类型、公共作者署名（缺失时明确标示）与回源链接相邻。“补全原文”入口支持最多60000字，保留段落并由用户核对完整性，不由 AI 代写原文。复选清单显示数量和移除动作，汇总确认后进入下一步；问题与结果显示对应来源，明确不计入消费者支持率。链接识别提供单独主动操作及识别状态，匹配后仍需核对，不匹配时保持手动填写。讨论草稿保留全部原文链接、完整概括与样本边界，提供复制和全文展开，并就地说明需用户核对后自行发布。

登录地图增加8条全球示意航线，使用同一地图坐标与低对比线条，标签说明区域；仅表达品牌的全球视野，不代表真实运输线路、已连接市场或额外数据覆盖。

### Decision disclosure

真实分析的“查看判定依据”使用原生可折叠区域，摘要始终给出去重后有明确立场的样本量。展开后依次显示原始条数、近重复合并与保留簇数、门禁说明、可用的Wilson区间及非随机样本限制。背景与所在主题正文同层，不使用装饰仪表盘；百分比采用等宽数字，窄屏允许标签与数值换行。

### Evidence links

发现下方的编号引用与证据卡一一对应。点击引用会切到相关证据、滚动定位、聚焦并展开原文；过滤为“不相关”时也能回到被引证据。缺少原始链接显示“暂无原始记录”，记录详情保留数据集或评论标识。

2026-12-03：零有效评论结果提供就地恢复区，按实际访问状态分别说明登录要求、访问阻断或尚无评论，保留商品与假设并连接精确 ASIN 的评论页。用户可切入既有中央导入区，读取本机保存的 HTML 或继续粘贴；读取、预览和确认均不触发模型调用，只有明确点击分析才提交选定评论。手机沿用工作台页签与同一恢复入口，不把来源受限误画成分析结论。

### Validation plan

计划区显示待验证缺口、消费者访谈、A/B 待测试文案和行动清单。开头保留草案标识和对应判断的下一步标题，避免重复概括后续区块；A/B 区仍就地说明尚未验证效果。勾选计数表达当前页面执行记录，不表示实验已执行或效果已确认。复制完整计划保留“尚未验证效果”的说明。

## Do's and Don'ts

### Do:
- **Do** 全站统一深蓝层级、浅色正文与银蓝操作，确保来源及状态可读。
- **Do** 让发现、引用、原文、来源与验证计划保持可追溯关系。
- **Do** 将真实项目、用户导入与明确标注的合成示例分开，保留来源、样本范围和缺失信息。
- **Do** 只在保存成功时显示已保存，失败时明确显示未保存。
- **Do** 在报告与交易动作旁保留真实分析模式和演示状态说明。

### Don't:
- **Don't** 把证据不足画成系统错误，或把待测试计划画成已验证成果。
- **Don't** 将证据用途 L1/L2/L3 当作权威性排名。
- **Don't** 从评论语言或 US/DE 站点推断消费者国籍。
- **Don't** 将模拟评论冒充真实记录，或制造缺失的原始来源链接。
- **Don't** 将本地规则叫作真实 AI，将演示权益叫作真实付费，或把提及率叫作差评率。
- **Don't** 用绿色正文或大面积绿色底替代中性阅读表面。

完整观点概括的编辑框随内容展开，最长1200字；左侧显示原文标题作来源索引，避免重复长概括。2026-12-07长概括双端独立复核pass，无截断或框内滚动。
