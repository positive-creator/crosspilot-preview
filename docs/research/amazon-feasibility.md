# Amazon 接入可行性与本轮真实验收记录

检查日期：2026-11-20（北京时间）。本报告区分文档支持、合成测试通过与真实账户实测。

## 本轮结论

| 项目 | 实际结果 |
|---|---|
| 候选旅行收纳商品 | BAGAIL 6 Set Packing Cubes，ASIN `B07PVFB73Y`，美国站 |
| 商品存在性 | [Amazon 商品页面](https://www.amazon.com/dp/B07PVFB73Y)的网页检索结果包含该标题与 ASIN；这不是本项目采集成功记录，也不是实时价格验证 |
| 后端采集预检 | 返回 `PROVIDER_NOT_CONFIGURED`；没有发起采集任务 |
| 真实商品 API 记录数 | **0** |
| 真实评论数 | **0** |
| 本轮采集/模型调用消耗 | **0 次调用，0 美元项目消耗**；未读取账户账单，不代表该账户其他活动的消费为零 |
| 模型实测 | 未配置模型，未调用；不能声称已验证真实 AI 的语义判断准确性 |
| 前端联调 | 已连接本机 FastAPI，真实返回凭证未配置错误，未回退 Mock |
| 成功分析验收 | 合成 provider/model 的 API 流程测试及合成 API 契约展示测试通过；**不构成真实数据验收** |
| Amazon.de | 单独保留 DE 站点与请求路径；全球商品接口有文档，DE 评论能力及本账户可用性尚未实测；不自动切 US |

预检原始结果保存在被 Git 忽略的 `backend/data/collection-preflight.json`。未配置凭证时不会调用收费接口。

## 项目及 Skill 审查

已阅读 [amazon-scraper-node README](https://github.com/brightdata/amazon-scraper-node)、`package.json`、Apache-2.0 LICENSE 与 [Bright Data skills README](https://github.com/brightdata/skills)。Node 仓库依赖 `@brightdata/sdk`，要求 Node 20+，使用 ESM；它是调用托管 API 的示例，不是免账号的本地离线爬虫。LICENSE 已下载并保留在 `docs/research/amazon-scraper-LICENSE.txt`；它涉及软件的许可、分发条件、免责声明等，不是评论内容的授权。本应用未复制该仓库源代码。

skills 仓库为 [MIT](https://github.com/brightdata/skills/blob/main/LICENSE)。已审查 Codex 自带安装器的路径检查、归档安全检查与复制行为，以及远端 `trigger.mjs` / `poll.mjs` 的用途、HTTP 与认证路径。使用自带安装器仅复制了 `scrape` 与 `billing` Skill 至当前用户 Codex skills 目录；没有执行远端触发脚本、注册账户、添加付款方式或购买服务。安装后的 Skill 下轮可用。

不直接运行 `npx skills add` 的远程安装链，也未安装整个 Amazon Node 项目。本项目复用维护者文档定义的 REST 协议，避免为 Python 后端增加 Node SDK 桥接。

## 为何选 REST

Node 仓库 README 提醒，SDK 评论过滤器拒绝 `max_reviews`，而 `limitPerInput` 在评论数据集可能返回空数组；解除限制可能变成无限量采集。官方 [Amazon endpoints](https://docs.brightdata.com/products/scrapers/amazon/send-first-request) 则明确提供 REST 输入 `max_reviews`。本项目只用 REST，保留 cap，不回退到无限量请求。

- US 商品：`gd_l7q7dkf244hwjntr0`。
- 非 US 全球商品（本项目只开放 DE）：`gd_lwhideng15g8jg63s7`。
- 评论：`gd_le8e811kzy4ggddlq`，一条输入 URL，`max_reviews` 默认 20，服务配置与请求共同限制，硬上限 50。
- 异步协议：trigger → 保存 snapshot ID → progress → snapshot JSON。POST 不自动重试，超时明确提示远端可能仍在运行。
- API Key 仅存在后端环境；REST 使用 Bearer header，不放 URL、前端或日志。

## 字段能力与缺失

官方输出 schema 列出商品标题、描述、卖点、价格/币种及评论 ID、标题、正文、评分、发布日期、验证购买与有用票等字段，**有字段定义不代表每条都返回，更不代表本轮已验证稳定性**。

| 请求字段 | 对应处理 | 本轮稳定性 |
|---|---|---|
| 商品 ASIN/标题/描述/卖点/价格/币种 | 读取 asin/title/description/bullet_points/final_price/currency | 未有真实记录，未验证 |
| 评论 ID/标题/正文 | review_id/review_header/review_text | 未验证；正文缺失被排除，ID 缺失保留内部哈希且不冒充原始 ID |
| 评分/日期 | rating/review_posted_date | 未验证；无法解析日期保留原字符串并将标准日期置空 |
| 已验证购买/有用票 | is_verified/helpful_count | 未验证；缺失 null，false 与 0 原样保留 |
| 语言 | 仅使用实际 language 字段 | 官方评论字段列表未保证提供；缺失时明确未知，绝不从站点推断 |
| 原始链接 | 仅接受返回的该站点评论定位 URL | 不从 ID 拼接 URL；商品 URL 不冒充评论 URL |
| 站点/采集时间/数据集定位 | 请求 US/DE 范围、应用实际采集时间、snapshot + row | 不是评论者国籍；数据集定位不是伪造的原始评论链接 |

原始 JSON、规范化记录、去重/排除计数、字段缺失计数保留在本地 SQLite。按 review_id 与规范化正文去重是 MVP 的保守策略，可能合并文字完全相同的独立评论，不能将去重后条数作为统计代表性保证。

## 费用与权限

[官方价格页](https://brightdata.com/pricing/web-scraper) 的公开 PAYG 列价为 $1.5/1000 records；[免费额度说明](https://docs.brightdata.com/general/account/billing-and-pricing/free-tier) 描述符合条件的新账户每月 5000 credits，Web Scraper 按交付记录计额度。不是对用户账户的报价或额度确认；用户账户的现有余额、专属价格、免费资格及剩余额度均未获授权读取。

若使用公开列价、无免费额度且成功返回 1 条商品 + 20 条评论，纯采集参考估算为 $0.0315；1 + 50 条参考为 $0.0765，均不含模型调用、税费或可能的账户差异。实际扣款只能以账户账单验证。本轮没有触发任务，实际项目调用消耗为 0。

后端默认 `ALLOW_DATA_COLLECTION=false`、`ALLOW_MODEL_CALLS=false`。填入凭证不会自动启用。需先由用户确认账户额度、预算及数据用途，再显式启用相应开关。本轮没有启用。

## 评论展示及使用边界

[Bright Data 服务协议](https://brightdata.com/license) 要求遵守适用法律和第三方权利，且对数据服务的再分发、竞争性使用等有约束。软件仓库的 Apache/MIT 许可只涉及其软件，不能推导为 Amazon 评论内容可任意商用或再发布。未完成用户账户具体合同、Amazon 相关条款与展示用途的权利确认，不作“商业展示已获授权”的结论。

实现上不返回作者姓名/主页等非必要个人信息，不公开原始数据库，不提交数据或密钥到 Git；原文与 AI 推断分开标注，建议只在确认允许的内部研究场景使用。公众演示应使用明确标记的合成样本，或经确认有权展示的必要原文摘录。

## 真实验收待办

用户在本机后端环境配置 Bright Data Key、模型根地址/模型名/Key，确认数据与模型费用后开启对应授权。先运行预检，再显式执行一次 US 商品 20 条以内采集。核对 snapshot、实际返回条数、字段缺失及前后账户用量，确认上限行为。之后才运行三假设 AI 分析，人工复核证据引用、翻译及立场。DE 须单独验证，失败时保留真实错误，不自动改站点。
