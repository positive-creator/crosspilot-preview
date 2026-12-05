---
name: 看山出海
description: 水平导航、中央证据画布与验证计划组成的跨境消费者研究工作台。
colors:
  voyage-navy: "#0b2035"
  navigation-navy: "#071827"
  silver-blue: "#a9c9ef"
  silver-blue-hover: "#c4dcf7"
  voyage-ink: "#09213b"
  login-navy: "#081c2d"
  login-card: "#0c253b"
  primary: "#087f75"
  primary-deep: "#07695f"
  ink: "#202731"
  muted: "#586674"
  secondary-text: "#6b7682"
  canvas: "#f4f6f7"
  paper: "#ffffff"
  line: "#e5e8ed"
  support: "#287252"
  support-surface: "#edf6ef"
  conflict: "#a36826"
  conflict-surface: "#faf2e6"
  insufficient: "#6a7084"
  insufficient-surface: "#eff0f6"
  refuted: "#973b3b"
  refuted-surface: "#fceeee"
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
  button-voyage:
    backgroundColor: "{colors.silver-blue}"
    textColor: "{colors.voyage-ink}"
    rounded: "{rounded.control}"
    padding: "11px 18px"
  button-voyage-hover:
    backgroundColor: "{colors.silver-blue-hover}"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.paper}"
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

# Design System: 看山出海

## Overview

**Creative North Star: "判断与证据相邻"**

看山出海以深蓝与银蓝建立首页和登录的品牌入口，山浪标识与原创山海图表达从中国观点走向海外验证。研究工作台仍以中性浅灰画布、白色研究表面和深灰文字承载高密度内容；青绿色集中在主要操作、选中状态和证据关联处。色彩帮助定位，完整文字与来源承担判断依据。

水平全局导航释放中央研究区域。企业假设、证据画布、验证计划形成稳定的操作关系；首页用可切换假设的交互预览展示同一机制。用户批准的参考提供研究组织、引用关联、实验计划和电商场景的方向，实际视觉保持克制与统一。

2026-12-06 更新：首页采用用户附件确定的深蓝左文右图构图，独立生成山海货轮视觉，不复制附件素材；登录与全局标识同步更名「看山出海」。品牌画面不代表真实地点、航线或运营成绩，工作台的证据状态与阅读规则保留。

2026-12-01 更新：保留中性浅色与青绿身份，调整首页为左侧问题标题、右侧说明与操作的非对称布局，简化预览引文分隔，提高小字可读性，并补齐移动端堆叠、工作台资料入口和当前页导航语义。方法参考 [oiloil《AI UI 设计工作流》](https://www.oiloil.org/articles/ai-ui-design-workflow)（作者于 2026-09-18 发布的 Bilibili BV1nbe16SESV 配套文字版）；参考范围为该文字版，未据此声称已完整观看视频。

**Key Characteristics:**
- 首页和登录以深蓝、银蓝、山浪标识建立品牌，研究区保持浅色阅读。
- 中性灰白表面与深灰正文，青绿色只作精确强调。
- 水平全局导航、中央证据画布、右侧验证计划。
- 发现可以定位到引用，原文和来源信息可继续展开。
- 支持、反对占优、冲突、不足均为明确的研究状态。

## Colors

品牌入口以深蓝承载白色文字和银蓝操作；研究区主强调为青绿色，阅读背景、分隔和文字采用中性灰。分析语义色使用低饱和浅底。

### Primary
- **沉静青绿**：主要按钮、关联引用、选择与交互入口；深青绿用于悬停。

### Secondary
- **山海深蓝 / 导航深蓝**：首页主视觉与首页导航、页脚的连续背景，限定于品牌入口。
- **银蓝**：首页主要操作与品牌强调，深色文字保证按钮可读；登录使用同色系浅蓝。
- **登录深蓝 / 卡片深蓝**：登录外壳与居中表单的层次，不替代工作台纸面。

### Neutral
- **深灰墨色**：主标题、发现、引文、访谈和行动正文。
- **中性次级灰**：分析说明、来源信息、界面帮助与历史元数据。
- **浅灰画布 / 白色纸面**：应用外部空间与研究内容区。
- **细灰分隔**：栏位、区块、来源与列表的安静结构。

### Semantic states
- **支持绿**：有一定证据支持；不承诺已验证卖点成立。
- **冲突琥珀**：需对照的相反观点。
- **不足蓝灰**：资料尚不能支持判断，不作为系统错误红色呈现。
- **反对红**：本批样本反对占优，独立于观点并存的冲突状态；完整标签限定结论的样本范围。

**The 语义可读 Rule.** 状态同时保留图标、中文标签和语义色，不用色彩代替判断文字。

## Typography

**Display Font / Body Font:** Segoe UI、PingFang SC、Microsoft YaHei 与系统无衬线回退；不依赖外部字体下载。

正文以中性深灰保持稳定阅读，标题靠字号和字重建立层级。首页深蓝区域标题使用近白色，手机为（40px），业务页标题缩小（25px）；这些断点值属于对应表面，不替代全局正文。

### Hierarchy
- **Display**：首页左对齐、近白色的两行品牌主张，与右侧山海图形成主次。
- **Headline**：业务页标题，位于项目上下文下方。
- **Finding**：当前假设的分析发现，紧邻引用入口。
- **Title**：面板与验证计划区块标题。
- **Body / Task**：全局正文与紧凑的分析、访谈、文案内容。手机问题、文案与行动提升到（14px）。
- **Evidence**：中文摘录，宽松行高；紧凑桌面缩为（14px），手机恢复原层级。
- **Metadata**：证据编号、语言、来源、日期和记录详情，以及多数帮助文字与标签以（12px）作为紧凑层级；首页预览的假设状态与手机模拟标识局部保留（11px），不作为新正文样式使用。

参考资料页的来源层级、语言、日期、样本与摘录提示使用可读的元数据字号（12px）；层级为深青绿，日期与样本为深辅助灰。它们承担来源判断，不沿用工作台局部微标签字号。

**The 正文优先 Rule.** 发现、引文与行动保持深灰可读，来源信息分层呈现但不省略。

## Layout

全局导航为水平顶部栏，桌面高度（68px），手机高度（65px）。激活项以深灰字重和底部青绿色细线标识，并通过 `aria-current="page"` 表达当前页面。手机隐藏桌面导航，使用菜单展开全宽导航区域。

常规工作台为左侧（244px）、中央自适应、右侧（310px）。紧凑桌面（1200px 及以下）调整为（225px / 自适应 / 285px），超宽屏（1600px 起）使用（280px / 自适应 / 352px）。证据画布始终是弹性主区。

首页主视觉最大宽度（1392px），桌面使用（1fr / 1.12fr）两列与（58px）间距，左侧标题、说明和操作，右侧山海图与明确标为模拟的紧凑证据示例，垂直居中。手机（760px及以下）改为文案、操作、图片和模拟示例的单列顺序，图片高度（250px）；首页手机导航高度（64px）。下方交互预览继续使用浅色表面，支持与反对引文纵向堆叠、横线分隔；流程仍为两列，各步骤顶部对齐。

平板（761–1050px）采用左侧产品（240px）和中央证据，验证计划移至下方。手机（760px 及以下）使用“产品与假设 / 证据对照 / 验证建议”页签；冲突证据由并排改为纵向，A/B 文案仍保留并排关系。历史表格在自身容器中滚动。

资料在分析后可折叠，假设选择仍可见。关联引用会返回相关证据列表、定位并聚焦证据卡，同时展开原文。卡片允许自然增高，元数据支持换行。

`/research` 沿用全局导航和浅灰阅读表面，内容容器最大宽度（1240px）。桌面将中文 L2 经验与德国 L3 监管资料分为两列，列间距（40px）；手机（760px及以下）按中文经验、监管资料顺序堆叠。页首依次为标题、资料用途边界、关键词检索，来源与核验限制贴近相应资料组。

**The 证据主区 Rule.** 重排与折叠可以压缩导航和资料，不能挤掉发现、证据与下一步计划。

## Elevation & Depth

工作区默认平面，靠白色内容面、细边框与中性浅灰分隔组织信息。主按钮不加抬升阴影。首页图像窗口以柔影从深蓝背景分离，小范围选择控件保留轻影。

### Shadow Vocabulary
- **山海图像窗口**（`0 24px 54px #020f1b70`）：只用于首页品牌主视觉窗口。
- **首页预览柔影**（`0 20px 45px -25px #2b4c2125`）：帮助真实产品预览从首页留白中分离。
- **模式选项轻影**（`0 1px 3px #20322912`）：只承载选中项的轻微层次。

**The 平面任务 Rule.** 证据卡、访谈和行动区不叠加装饰阴影。

## Shapes

标签、字段、按钮、证据卡和研究外壳按层级使用轻微递增圆角。证据卡用细边框，定位态改变边框与极浅背景；不使用夸张描边或悬浮变形。图标延续 Lucide 的细线条，圆形用于头像、加载与状态点。

品牌标识为（32×32）坐标中的线性山峰与波浪，使用 `currentColor` 跟随所在表面；首页山海图窗口圆角为（14px），图像与模拟证据底座共用一个外壳。

## Components

### Buttons

主按钮是青绿实底、白色文字；次按钮是白底灰边。标准操作使用（13px）字号，小型按钮使用（12px）。颜色过渡（150ms），禁用态降低不透明度（0.48），键盘焦点使用清晰描边（3px）及间隔（3px）。手机图标按钮为（40px）最小热区；原文开关为（44px）。

首页品牌主按钮为银蓝实底、深蓝文字，次按钮为透明深蓝底与浅色细边；保持登录开始验证与模拟演示两个清楚入口。研究区继续使用青绿按钮。

### Chips

四种分析状态保留图标与完整标签，反对状态显示“本批样本反对占优”。判断支持/反对和证据用途 L1/L2/L3 是不同标签维度。模拟示例与真实来源记录的标识始终贴近引文；语义标签不伪装为商业成果。

### Cards / Containers

证据卡优先展示编号、立场与引文，再提供原文开关、来源、语言、日期、样本和可展开记录详情。定位态以克制边框强调。真实来源中的 AI 立场理由另标“AI 推断，需结合原文复核”。

首页交互预览保留假设切换与对应证据、计划；引文使用平面排版和简单分隔线，避免每条引文重复嵌套卡片。桌面支持与反对之间使用竖向细线，手机改用横向细线。

### Inputs / Fields

中性白底、灰色细边框、清晰深灰输入。聚焦使用青绿边框和浅色外环。资料字段可收起，数据来源与模式切换保留各自上下文。

普通工作台默认真实评论导入并显示模型名；演示模式在分析按钮旁提供保留输入的“改用真实 AI 分析”，零有效评论不展示为已完成 AI 判断，回看入口仅指向含有效评论及 AI 判定的快照。

### Navigation

顶部导航连接概览、工作台、中文经验与监管资料、历史。项目面包屑与市场/渠道信息属于项目上下文，不承担全局导航。手机把全局导航和工作台页签分开，避免混淆两种层级。

登录入口使用深海蓝背景、银蓝操作与居中用户名/密码卡片，山浪标识和「看山出海」名称与首页统一，公开测试号就地展示；真实陆地轮廓上的路径仅为出海市场示意。首页以观点到证据的路径和登录 CTA 连接该场景，登录后导航显示角色与退出并隐藏旧访问码字段；工作台仍保持中性白灰阅读表面。

工作台左侧的研究边界说明提供“查找中文经验与监管资料”入口，连接 `/research`。工作台标题不重复解释已由面板和项目上下文表达的用途。

知乎关联入口 `/zhihu` 沿用现有中性白灰与青绿，按 Operate 方向服务来源选择、观点编辑和进入工作台的连续操作；桌面主内容与说明侧栏分开，手机改为单列。`/embed` 使用紧凑 H5 外壳打开完整流程，入口就地标明“尚未接入知乎官方板块”，避免暗示官方接入。

知乎入口先检查服务状态，启用时默认实时模式并提示主动检索，未启用时展示历史摘录；页面打开不自动提交实时检索。

### Reference records

历史资料以分隔线组织连续阅读，先展示L2/L3用途、语言和发布日期，再展示原文摘录、样本量与回源入口。监管摘录明确提示最多300字符、可能截断；缺少原始响应或未经核验的详情链接就地说明。L2/L3独立于消费者支持/反对证据，不将背景资料绘制为偏好结论。

知乎来源列表使用文档式分隔，摘要最多300字，来源类型、公共作者署名（缺失时明确标示）与回源链接相邻。选中来源后聚焦观点输入并滚动到编辑区域；工作台用独立背景区保留该来源，明确不计入消费者支持率。讨论草稿保留原文链接与样本边界，提供复制和全文展开，并就地说明需用户核对后自行发布。

### Decision disclosure

真实分析的“查看判定依据”使用原生可折叠区域，摘要始终给出去重后有明确立场的样本量。展开后依次显示原始条数、近重复合并与保留簇数、门禁说明、可用的Wilson区间及非随机样本限制。浅色底与正文同层，不使用装饰仪表盘；百分比采用等宽数字，窄屏允许标签与数值换行。

### Evidence links

发现下方的编号引用与证据卡一一对应。点击引用会切到相关证据、滚动定位、聚焦并展开原文；过滤为“不相关”时也能回到被引证据。缺少原始链接显示“暂无原始记录”，记录详情保留数据集或评论标识。

2026-12-03：零有效评论结果提供就地恢复区，按实际访问状态分别说明登录要求、访问阻断或尚无评论，保留商品与假设并连接精确 ASIN 的评论页。用户可切入既有中央导入区，读取本机保存的 HTML 或继续粘贴；读取、预览和确认均不触发模型调用，只有明确点击分析才提交选定评论。手机沿用工作台页签与同一恢复入口，不把来源受限误画成分析结论。

### Validation plan

计划区显示待验证缺口、消费者访谈、A/B 待测试文案和行动清单。开头保留草案标识和对应判断的下一步标题，避免重复概括后续区块；A/B 区仍就地说明尚未验证效果。勾选计数表达当前页面执行记录，不表示实验已执行或效果已确认。复制完整计划保留“尚未验证效果”的说明。

## Do's and Don'ts

### Do:
- **Do** 使用中性灰白组织内容，以青绿色精确标记交互和关联。
- **Do** 让发现、引用、原文、来源与验证计划保持可追溯关系。
- **Do** 保留模拟模式、来源、样本范围和适用市场边界。
- **Do** 只在保存成功时显示已保存，失败时明确显示未保存。

### Don't:
- **Don't** 把证据不足画成系统错误，或把待测试计划画成已验证成果。
- **Don't** 将证据用途 L1/L2/L3 当作权威性排名。
- **Don't** 从评论语言或 US/DE 站点推断消费者国籍。
- **Don't** 将模拟评论冒充真实记录，或制造缺失的原始来源链接。
- **Don't** 用绿色正文或大面积绿色底替代中性阅读表面。
