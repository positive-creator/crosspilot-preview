# Bright Data Amazon 本地接入（2026-11-26）

## 当前验收状态（真实接口已测试）

本地 Key 已填写并被后端识别。真实搜索返回 2 条商品，商品详情成功 1 条（ASIN `B08S35399Y`）。评论接口完成，但仅返回一条 `error_code=blocked` 的错误记录：`Sign in to see customer reviews.`；**可用评论 0 条，未运行 AI，未取得任何评论立场结论**。这是部分数据验收，不是完整评论分析成功。

已将真实商品资料与评论受限提示接入页面；桌面和手机实测“搜索 → 选商品 → 展示商品/证据缺口 → 保存 → 重开历史”通过。复核使用缓存，并强制后端新增采集预算为 0，未重触发远端任务。

目前进程强制零新增预算；本地 .env 的月限额收紧至 6，账本已保守计入 6，其中含首次 HTTP 400 失败请求的 2 条预留。远端快照共返回 4 条记录（搜索 2、商品 1、评论错误 1）。**6 是本地预算占用，不是账户实际扣款**。密钥读取免费额度接口返回 403，实际余额与扣减需在 Bright Data 控制台核对。没有充值、修改付费服务或启用模型。

报告：`backend/data/brightdata-smoke.json`。截图：`docs/screenshots/desktop-brightdata-real.png` 与 `mobile-brightdata-real.png`。数据和 Key 文件均不进入 Git。

## 本地密钥位置（已填写，无需重复）

1. 用记事本打开 `D:\seaout_success\backend\.env`。
2. **第 2 行**为 `BRIGHTDATA_API_KEY=`，在等号后粘贴完整 API Key，不要写入引号或添加空格，不要发到聊天中。
3. 保存。其他参数已准备：`ALLOW_DATA_COLLECTION=true`、`MAX_REVIEWS=2`、`SEARCH_LIMIT=2`、`MONTHLY_CREDIT_BUDGET=6`（当前预算已占满）、`CACHE_TTL_SECONDS=86400`。模型保持未启用，不产生模型费用。
4. 回复“已填写”，便可继续由开发助手运行验收。已启动的后端需要重启以读取新配置；不要反复点击采集。

.env 不进入 Git，也不会进入 Docker 镜像。密钥只由后端读取，仅发送到 `api.brightdata.com` 的 Authorization 请求头。前端经同源代理访问本地接口。不要把密钥放到 `NUXT_PUBLIC_*`，不要提交 .env，不要共享 backend/data 数据库。

## 官方接口核对

主机 `https://api.brightdata.com`，认证 `Authorization: Bearer <后端密钥>`。

| 功能 | Dataset ID | 单条 input 参数 |
|---|---|---|
| 商品搜索 | `gd_lwdb4vjm1ehb499uxs` | 必填 `keyword`、`url`（站点首页）；可选 `pages_to_search`，本项目固定 1 |
| US 商品详情 | `gd_l7q7dkf244hwjntr0` | 必填 `url`（商品链接）；可选 asin、origin_url、zipcode、language、all_variations。本项目不采集全部变体 |
| DE/全球商品详情 | `gd_lwhideng15g8jg63s7` | 必填 `url`；可选 bought_past_month、zipcode。DE 仍待真实验收 |
| 商品评论 | `gd_le8e811kzy4ggddlq` | 必填 `url`；可选 `max_reviews`、`reviews_to_not_include`、`variation_specific`。本项目 `max_reviews=2` |

三个功能共用异步触发地址：`POST /datasets/v3/trigger?dataset_id=<上表ID>&include_errors=true&notify=false&limit_per_input=<上限>`。

请求体使用：

```json
{"input":[{"keyword":"packing cubes","url":"https://www.amazon.com","pages_to_search":1}],"limit_per_input":2}
```

详情请求体：`{"input":[{"url":"https://www.amazon.com/dp/有效ASIN"}],"limit_per_input":1}`。

评论请求体：`{"input":[{"url":"https://www.amazon.com/dp/有效ASIN","max_reviews":2}],"limit_per_input":2}`。

本次实测：Amazon collect_by_url 拒绝了通用文档的包装对象请求格式（HTTP 400，未生成快照）；改用 Amazon 专属示例的裸数组后成功。当前 provider 使用裸数组，返回上限保留在 query 中，评论另含 input.max_reviews。旧的包装对象示例仅作通用文档对照，不是当前实际发送格式。

返回 `snapshot_id` 后，使用 `GET /datasets/v3/progress/{snapshot_id}` 查询状态；ready 后使用 `GET /datasets/v3/snapshot/{snapshot_id}?format=json` 下载。同步地址为 `POST /datasets/v3/scrape`，超时仍可能返回快照；本项目复用已有 REST 异步流程，不迁移到新的 SDK，不重试收费 POST。

## 首次成本与额度

官方免费额度规则：Web Scraper API 按返回记录计数，1 条约消耗 1 Credit。首次计划搜索最多 2 条 + 单商品详情 1 条 + 评论最多 2 条，**预计最多 5 Credits**。请求同时在 body 和 query 设置返回上限。实际扣减仍以账户读数/账单为准；不能用下载后截断代替远端限制，不能承诺第三方永不超出限制。发现远端超限会记录实际条数并停止，不继续后续采集。

本地月预算初始默认 5、配置硬上限 50（本次因失败预留临时上调至 7，完成后收紧至 6），并非账户真实余额。UTC 月份分别记账；SQLite 事务防止多个进程超卖本地预算。超时、网络故障、无快照、远端失败等不确定情况保留预算与请求指纹，相同请求不能再次触发。错误输入也可能计费，因此失败不会自动退款或重试。

首次真实测试先读 `GET /trials/free_tier`（免费只读），要求启用免费额度且至少剩余 5 Credits。如果密钥无 billing.read 权限（Admin/Finance 才支持），默认停止。仅当用户已明确提供额度时，可人工传入 `--reported-free-credits 5000` 在 403 情况下使用用户报告的额度继续有界功能测试；报告明确保留未核验标识。401、网络故障或额度不足均不回退。此接口是最新官方文档新增内容，本地 billing Skill 的“免费额度无法 API 查询”说明已过时；以最新官方文档为准。采集后读取额度差只用于观察，可能有结算延迟或其他任务，不能当作本任务最终账单。

不创建 zone、不购买数据集、不充值、不添加付款方式、不修改付费计划或自动充值设置。已有账户的自动充值状态未修改。

## 缓存与去重

- 原始 API 结果按 Dataset、输入、上限哈希缓存到 `backend/data/crosspilot.sqlite`，默认 24 小时。命中后不发外部请求，保留原快照和采集时间。
- 搜索按关键词、站点和上限缓存；按 ASIN 去重。不同站点隔离。
- 评论按原始 ID 与正文哈希去重，已有近重复聚类继续用于 AI 判定门禁。
- 数据库同时保存原始返回、触发快照、规范化数据、本地预算、未确认请求和前端任务。服务重启不会自动重触发。
- 本地预算不覆盖其他程序/控制台消耗。不要删除数据库来清零额度；遇到未确认任务应先查询原快照，再人工核对。

## 本地接口与页面

- `POST /api/amazon/search`：keyword、marketplace、limit；后端强制搜索上限 2。
- `GET /api/amazon/budget`：本地预算读数，不是 Bright Data 账户余额。
- `GET /api/amazon/products/{asin}` 和 `/reviews`：只读取缓存，不触发采集。
- `POST /api/analysis`：复用原任务流程，最多 2 条评论；缺模型但未启用模型调用时，只展示真实原文和系统不足说明，不伪造 AI 结论、译文或 A/B 文案。
- 原有 `GET /api/analysis/{task_id}` 可查询任务结果。搜索较慢时前端允许等待 5 分钟；POST 不自动重试。

当前测试页面为 `http://127.0.0.1:3001/workspace`，测试后端为 `http://127.0.0.1:8001`，避开已有 3000/8000 服务。

页面选择“真实分析模式” → 输入关键词 → 搜索 → 选择商品 → 填写目标市场和卖点 → “开始真实分析” → 查看商品、原始评论与来源 → 保存历史。未启用 AI 时不能判断卖点获得支持。

首次自动验收命令（仅在 Key 已填写后执行）：

```powershell
cd D:\seaout_success
.venv/Scripts/python.exe -X utf8 -m backend.scripts.brightdata_smoke --execute
```

不带 `--execute` 只做本地配置预检，不联网、不消耗。脚本复用页面同一数据库与搜索缓存；成功后在页面用同一关键词与商品可验证缓存全流程，无需重新消费。脚本强制不运行 AI，运行报告不含密钥。若失败，应读取报告和既有快照，不能循环重跑。

## 官方依据（本次已读取）

- [Amazon 五类接口与示例](https://docs.brightdata.com/products/scrapers/amazon/send-first-request.md)
- [异步请求、返回上限与快照](https://docs.brightdata.com/api-reference/rest-api/scraper/asynchronous-requests.md)
- [免费额度规则](https://docs.brightdata.com/general/account/billing-and-pricing/free-tier.md)
- [只读免费额度接口与权限](https://docs.brightdata.com/api-reference/account-management-api/Get_free_tier_credits)
- [官方 Scraper 目录](https://docs.brightdata.com/scrapers.json)

官方公开文档和三个接口的机器可读 schema 副本在 `docs/research/brightdata/`。未发现项目内独立的 Amazon SKILL.md；复用的是 `backend/app/provider.py`、`normalizer.py`、`storage.py`、`service.py` 与既有前端 DTO/任务流程，并使用本机 scrape、billing 技能核对实现。

## 本轮验证记录

- 后端：58 项合成测试通过，包括预算持久化、未知结果不退款、不重触发、原始缓存跨实例复用、远端超限停止、无模型原文展示。
- 前端服务：8 项测试通过；TypeScript 类型检查通过。
- 浏览器：16 个桌面/手机用例分别通过。第一次运行暴露历史资料页测试在 SSR 水合前输入的竞态，加入挂载等待；另一次移动端页面加载因开发服务器热重载超时，单独复核通过。没有把这两次整套运行写成一次无失败通过。
- 本机 Nuxt 代理实测：health=200、budget=200、缺 Key 的 search=503/PROVIDER_NOT_CONFIGURED，说明搜索已通过代理到后端且未配置时不会消费。
- Git：.env 与 backend/data 已忽略，.env 无 Git 历史；本轮未创建提交。git diff --check 无空白错误。
- 真实外部数据：尚未执行。模型：未调用。真实功能/实际扣减尚待 Key 填写后验收。
- 最终生产构建：npm run build 成功。

## 本轮修复与验收明细

- 修复实际 Amazon 接口的数组请求格式；限制仍由远端 query 生效，搜索实测严格返回 2 条。
- 修复连续预留不同条数时的预算累计 SQL，按每笔预留重算账本；新增回归测试，未清零失败预留。
- 评论原始返回是登录要求错误，保留为原始错误，绝不转换成消费者正文。系统只显示真实商品和明确缺失说明；不运行模型，不生成访谈问题或 A/B 文案。
- 未启用模型时，若将来取得有效评论，证据显示“未判断”，不把未分类标成 AI 中立结论。
- 后端 60 项合成测试通过，前端 8 项通过，类型检查通过；真实缓存业务桌面/手机分别通过，缓存前后预算占用不变。
- 本地真实 Key 扫描：app、server、前端构建产物、backend/data 报告、Git 历史均为 0 次匹配。扫描结果只输出计数，不打印 Key。

### 若要排查评论来源

可向 Bright Data 支持反馈以下内容（本项目未替你发送消息）：

> Amazon Reviews dataset `gd_le8e811kzy4ggddlq`，ASIN `B08S35399Y`，snapshot `sd_mwx4zfuh161lfjr6lt`，2026-11-26，仅 max_reviews=2。任务返回 `error_code=blocked` / `Sign in to see customer reviews.`。请确认该来源当前可用性及是否有合法可用的公开评论数据路径；请勿开通付费服务或重新运行大任务。

不要为此把 Amazon 账号密码或会话 Cookie 写进项目，不要在来源问题未解决前循环重跑。无需为了读取账单而扩大现有 Key 权限；可以人工查看控制台免费额度。

## 同步原 Render 链接

沿用 `crosspilot-preview.onrender.com` / 原 Render Free 服务，不创建新服务。已加入不含密钥的规范化商品与任务快照；未发布完整 SQLite 或原始提供器缓存。Docker 的 PREVIEW_SNAPSHOT_ENABLED=true 在启动时恢复快照，并强制关闭数据采集、模型调用与新增预算，平台同名开关不能意外启用消费。

直接入口：[真实采集快照](https://crosspilot-preview.onrender.com/workspace?task=e521b638-a372-4c6d-9da4-b3f6740b8da9)。页面仅通过 GET 读取结果并保存到访问者自己的浏览器历史；本轮新增桌面/手机测试验证无任何 POST。普通工作台也有“查看真实采集结果”入口。

云端不需要本地 Bright Data Key；本地 .env 不进入 Git、镜像或日志。只发布真实商品资料、已规范化的缺失统计与清晰来源限制，不发布伪造评论。
