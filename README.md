# CrossPilot 2.0

线上真实采集快照：[直接查看商品与评论受限状态](https://crosspilot-preview.onrender.com/workspace?task=e521b638-a372-4c6d-9da4-b3f6740b8da9)。Docker 预览启动时恢复不含密钥的规范化快照；未配置独立访问码时强制关闭采集/模型调用并设新增预算为0。配置访问码且显式启用服务后，可以受保护地提交真实任务。Free 实例重启后仍可查看内置快照，不会因此重新调用 Bright Data。

> 2026-11-26 Bright Data 接入更新：[本地密钥填写、三类 API、5 Credits 首测与安全机制](docs/research/brightdata-integration.md)。当前 Key 已配置；搜索 2 条、商品详情 1 条真实验收成功，评论 API 返回登录限制（0 条可用评论）。真实缓存的桌面/手机流程与历史保存已通过，新增采集已锁定。下文较早的 20/30 条测试建议已由本地默认 2 条、预算 5 Credits 覆盖。

跨境消费者认知差验证 Agent。现有 Nuxt 工作台已接入 FastAPI 的 Amazon REST 数据流程与可配置模型接口，同时保留第一阶段演示。

**当前真实验收状态：Bright Data 搜索与商品详情成功；评论接口返回 Amazon 登录限制，尚无可用评论。未运行模型。账户实际扣减因 billing.read 权限不足未核验；不能报告为 0 消耗或完整评论分析成功。**

[Amazon 可行性、费用、许可与验收报告](docs/research/amazon-feasibility.md) · [视觉规范](DESIGN.md)

## 运行

项目已在本机创建 `.venv`。后端使用 Python 3.14.3，前端 `npm run` 优先使用项目安装的 Node 24.15。

```powershell
cd D:\seaout_success
# 新环境先安装 Node 24.15+、Python 3.12+，创建虚拟环境：python -m venv .venv
npm install
.venv/Scripts/python.exe -m pip install -r backend/requirements-lock.txt
# 终端一：仅监听本机的 FastAPI
npm run backend:dev
# 终端二：Nuxt，使用同源代理连接后端
npm run dev
```

首页：http://localhost:3000/ 。工作台：http://localhost:3000/workspace 。演示案例：http://localhost:3000/workspace?demo=1 。后端健康检查：http://127.0.0.1:8000/api/health ，API 文档：http://127.0.0.1:8000/docs 。

Nuxt 服务端默认代理到 `http://127.0.0.1:8000`，如需调整，在运行前设置 `NUXT_API_BASE`，不要使用 public 环境变量存放密钥。后端与前端默认仅用于本机，无用户认证；公开部署前必须为付费操作增加认证、配额与限流。

## 同伴方案接入（2026-11-26）

新增 `/research`（中文经验与德国监管资料）及只读 `/api/evidence?query=旅行收纳包`：读取同伴提供的3条知乎 L2 历史摘录与 Safety Gate L3 近邻品类记录，支持人工中英词表检索、来源回链、缺失提示、六字段校验与原始响应缺失说明。默认全程离线，不消耗知乎或模型额度。L2/L3 不进入偏好判定。

来源版本、版权与适配说明见 `reference_data/UPSTREAM.json`；代码保留 MIT 版权声明，监管数据保留 CC0 许可。未导入 MARC、美国试点评论或其他基准数据；没有把它们作为德国一手证据。`backend/companion` 保存同伴模块，`backend/app/decision.py` 将现有 Amazon 判断接入同一套去重、门禁与区间规则。原有自定义卖点、历史保存与演示流程保留。

线上预览：https://crosspilot-preview.onrender.com/research 。真实分析继续默认关闭；德国授权消费者反馈、真实模型调用验收仍未完成。

## Render 公网演示部署

仓库根目录的 `Dockerfile` 会构建 Nuxt，并将 FastAPI 与前端部署在同一个 Web Service 中。Render 选择 Docker、Free 方案即可，启动命令使用镜像默认值。`scripts/serve.py` 将前端绑定到 `0.0.0.0:$PORT`，后端仅在实例内部监听；公网健康检查路径为 `/api/health`。

默认 `ALLOW_DATA_COLLECTION=false`、`ALLOW_MODEL_CALLS=false`，无需密钥即可查看 `/workspace?demo=1` 的模拟演示。真实分析缺少配置时明确报错，不会自动生成模拟结论。优先使用下表的 `MODEL_*` 配置，也兼容同伴的 `LLM_API_BASE / LLM_API_KEY / LLM_MODEL`，地址另兼容 `LLM_API_URL`；不要为同一配置同时填写两套名称。

Render Free 实例的本地 SQLite 会在休眠、重启或部署后丢失；本次配置用于演示。真实分析长期使用前还需完成认证、调用限额及持久化存储。平台环境变量在服务的 Environment 页填写，不能将本地 `.env` 提交到仓库或镜像。

## 配置真实调用

### 阿里云百炼 Qwen3.8-Max

当前线上模型预设为 `qwen3.8-max-0902`，北京兼容地址为 `https://dashscope.aliyuncs.com/compatible-mode/v1`。`MODEL_ENABLE_THINKING=false`、`MODEL_TEMPERATURE=0.1`、`MODEL_MAX_TOKENS=12000`、`MODEL_TIMEOUT_SECONDS=180`。HTTP 使用顶层 `enable_thinking` 字段、JSON Object 模式，服务端继续执行 schema、逐字引文、全量ID与统计门禁校验。截断/限流/鉴权失败不自动重试。

1. 打开[百炼北京 API Key 管理](https://bailian.console.aliyun.com/cn-beijing/model/settings/api-key)，创建具有目标模型调用权限的北京地域百炼 API Key。参考[官方密钥文档](https://help.aliyun.com/zh/model-studio/get-api-key/)。不要混用 Coding Plan / Token Plan 专属 Key。
2. 打开[Render Environment](https://dashboard.render.com/web/srv-dc34kae8bjmc73ei4nmg/env)，点击 Edit → Add Environment Variable，Key 填 `MODEL_API_KEY`、Value 填完整密钥，选择 Save and deploy。不要把密钥放入前端或聊天。
3. 地址、模型ID与推理选项由本项目配置；模型调用授权 `ALLOW_MODEL_CALLS` 当前保持 `false`。填入密钥后还需明确确认百炼费用与将评论发送到模型，才开启调用并做首次验证。完整商品分析仍需独立的 Bright Data 数据源凭证与采集授权；没有评论时不调用模型。首次真实调用及语义效果仍待凭据验收。

提示词位于 `backend/app/prompts.py`，约束逐假设逐评论分类、比较偏好、逐字引用、中文译文、市场边界、开放式访谈和待测试文案。服务端负责最终判定，模型不自行统计总体结论。

本机模型预检（默认不联网）执行 `npm run backend:model-check`。确认模型费用并配置本机密钥、`ALLOW_MODEL_CALLS=true` 后，可执行 `npm run backend:model-check -- --execute`：仅用一条明确标记的合成评论验证模型接口与引文，不请求 Bright Data、不证明真实研究准确率。线上 `/api/health` 返回配置布尔值与提示词版本，不返回密钥。

官方参考：[模型能力](https://help.aliyun.com/en/model-studio/qwen3-8-max) · [结构化输出](https://help.aliyun.com/zh/model-studio/qwen-structured-output)。

复制 `backend/.env.example` 到 `backend/.env`，在本机编辑，不要把 Key 发到聊天或提交 Git。

| 配置 | 用途 |
|---|---|
| BRIGHTDATA_API_KEY | Bright Data REST Bearer 凭证，也兼容 BRIGHTDATA_API_TOKEN |
| MODEL_BASE_URL | 支持 Chat Completions + JSON 输出的模型根地址，如供应商的 `/v1` |
| MODEL_NAME / MODEL_API_KEY | 模型名称与凭证 |
| MODEL_MAX_TOKENS / MODEL_TOKEN_LIMIT_FIELD | 输出 token 上限默认12000（最大16000），限额字段可按供应商选择 max_tokens 或 max_completion_tokens |
| MAX_REVIEWS | 服务端评论预算，默认30，最大50；不足30条去重后有明确立场的样本只作探索 |
| ALLOW_DATA_COLLECTION | 默认 false；仅在用户确认账户权限、额度、费用及数据用途后启用 |
| ALLOW_MODEL_CALLS | 默认 false；仅在用户批准模型费用后启用 |

配置变化后重启后端。仅填入凭证不会启用调用。本次没有修改这两个授权开关。免费额度、余额、账户价格和商业展示权限均未获得确认。

先执行**不消费的预检**：

```powershell
.venv/Scripts/python.exe -X utf8 -m backend.scripts.collect_one
```

仅在凭证、使用权限和费用均已确认并显式启用采集后，人工执行一次小样本采集：

```powershell
.venv/Scripts/python.exe -X utf8 -m backend.scripts.collect_one --execute --asin B07PVFB73Y --marketplace US --limit 20
```

此命令会触发可能计费的真实数据任务。默认不带 `--execute` 不发起采集。DE 必须单独验证：传入 `--marketplace DE` 与该站点真实商品，不能自动改用 US 后称为德国洞察。

在工作台切换“真实分析模式”，填写 ASIN/所选站点商品 URL、目标市场和3–5条假设。任务先检查数据与模型配置，再采集、清洗、推理、校验并展示结果。缺任一条件时不会先消耗采集费用。

## 实现及数据边界

- Amazon 数据通过官方维护的 REST Scraper API：商品 + 带 `max_reviews` 的评论任务；未使用 Node SDK 有问题的评论上限，也不回退无限量采集。
- 一次一个商品，评论默认30、硬上限50；服务端最多一个执行中任务和一个等待任务。POST 不自动重试。快照在轮询前保存，超时后先查任务/快照，不要重复提交。服务重启把中断任务标记失败，不暗中重触发。
- 原始 JSON、快照 ID、商品、规范化评论、字段缺失计数、去重与排除统计、任务、模型结构化输出保存在 `backend/data/crosspilot.sqlite`。该目录及 `.env` 已忽略，不公开原始数据接口。
- 日期只解析完整格式；缺字段为 null。语言不从域名推断，价格/币种不按站点补值。商品链接不冒充原始评论链接。没有评论 ID 时使用明确的内部哈希；数据集 snapshot:row 定位不是伪造的评论 URL。
- 每条评论与每条假设关联，输出 SUPPORT / OPPOSE / NEUTRAL / IRRELEVANT 与理由。模型输出必须覆盖全部输入 ID、无重复，引文必须能在对应原文逐字找到，否则整份结果拒绝。
- 摘要由服务端按通过引文校验的逐条立场生成。展开证据卡可高亮实际使用的摘录。模型生成的立场、译文和验证建议仍应结合原文复核。
- 真实分析先以字符3-gram近重复聚类，再统计支持/反对的簇代表；有明确立场的样本不足30条时为 INSUFFICIENT。过门禁后按 Wilson 95% 比例区间映射 LIMITED_SUPPORT / REFUTED / CONFLICT / INSUFFICIENT，保留原文与去重标记。区间只描述本批非随机样本，不能消除选样偏差或证明市场整体偏好。已知采集站点与目标市场不符时强制不足。预设演示场景仍标为模拟示例，不应用真实分析门禁。
- 排除明确来自其他站点的评论。单商品样本仅用于提出验证线索，站点、评论语言与用户填写的目标市场均不能确认评论者所在地或国籍。
- AI 推断与评论原文分开；A/B 草案标记“待测试文案”。没有可用评论时不调用模型、不生成虚构问题或文案，并说明未执行分析。
- 前端保留浅色三栏与响应式页签，增加真实/演示切换、来源输入、后端进度、缺配置错误、相关/不相关筛选、站点、采集时间、评分/验证购买/有用票和 AI 理由。
- 演示评论始终是“模拟示例”；自定义商品不会套用旅行收纳包固定结果。历史项目可保存演示或真实分析摘要（最近50条），查看历史不触发新采集。

## API

| 接口 | 行为 |
|---|---|
| GET /api/health | 健康状态、配置与授权布尔值，不返回密钥 |
| GET /api/amazon/products/{asin}?marketplace=US | 读取本地商品缓存；未采集返回404，不因GET触发费用 |
| GET /api/amazon/products/{asin}/reviews?marketplace=US&limit=20 | 读取本地评论、采集统计和时间 |
| POST /api/analysis | 提交任务，202返回任务ID；缺配置返回明确503/403错误 |
| GET /api/analysis/{task_id} | 轮询状态、实际阶段、结果或错误；不会重触发采集 |

POST 示例（此文档示例本身不执行）：

```json
{
  "asin_or_url": "B07PVFB73Y",
  "marketplace": "US",
  "target_market": "美国站商品评论",
  "max_reviews": 20,
  "hypotheses": [
    {"id":"capacity","text":"容量越大越好"},
    {"id":"compartments","text":"隔层越多越好"},
    {"id":"price","text":"价格越便宜越有吸引力"}
  ]
}
```

## 文件结构

```text
app/pages/                     首页、工作台、历史（保留已有实现）
app/components/                EvidenceCard、ValidationPanel、AmazonSourceForm 等
app/data/demo.ts               明确标记的第一阶段 Mock 数据
app/types/{index,api}.ts        页面及 API DTO
app/services/{analysis,api}.ts  演示服务、HTTP 任务轮询与结果适配
app/services/projects.ts       本地项目历史与读取校验
server/api/[...path].ts         Nuxt 到 FastAPI 的同源代理
backend/app/config.py          后端环境与外部调用授权检查
backend/app/models.py          Pydantic 请求、评论、立场、模型输出、任务
backend/app/provider.py        AmazonDataProvider（REST，保存快照、不重试POST）
backend/app/normalizer.py      AmazonDataNormalizer（去重、日期、空值、来源）
backend/app/engine.py          EvidenceExtractor、EvidenceAnalyzer、ValidationGenerator、模型适配
backend/app/service.py         AnalysisService（采集→清洗→推理→校验）
backend/app/storage.py         SQLite 原始与规范化记录、任务、缓存
backend/app/main.py            FastAPI 路由、错误和来源检查
backend/scripts/collect_one.py 无消费预检 / 显式单商品真实采集
backend/tests/                 全部使用明确标记的合成数据或HTTP替身
```

## 测试与构建

```powershell
npm run test:backend
npm test
npm run typecheck
npm run build
# 先运行 backend:dev 与 dev；真实模式未配置测试要求默认空凭证
npm run test:e2e
```

第二阶段已通过35项后端测试。本次界面改版通过7项前端服务测试、12项桌面/手机浏览器测试，以及类型检查和生产构建。浏览器测试使用本机 Microsoft Edge 独立无头实例，可按平台修改 `playwright.config.ts`。

回归覆盖：A 明确支持、B 明确反对、C 拉链评论不相关，双向证据、单条支持不足、原文引用造假拒绝、字段缺失、重复记录、源失败/超时、模型失败、缓存、站点隔离、跨来源请求、缺配置前置阻断、真实前后端未配置联调、合成 API 契约展示和原演示全流程。

后端成功流程测试使用注入的 SyntheticProvider/SyntheticModel；浏览器成功展示测试使用明确的合成 HTTP 契约样本。**这些不证明实际 Amazon 采集成功或真实模型准确性。** 实际成功采集测试待凭证与用户费用批准，未伪造通过记录。

Python 最新 Starlette 对 httpx TestClient 有一条弃用提示，测试仍通过；依赖版本已记录在 requirements-lock.txt。Windows 受限沙箱可能阻止浏览器、Python SQLite写入或Nuxt产物写入，本轮在普通本机用户环境完成所需验证。

## 本次界面改版

- 顶部导航与中性浅色界面，桌面采用“产品与假设 / 证据对照 / 验证计划”三栏；平板重排、手机页签切换。
- 结论引用可以定位并展开对应评论，支持与反对并排对照；日期、语言、来源与样本边界保持可见，完整记录按需展开。
- 验证计划包含访谈问题、并排 A/B 待测试文案、可勾选行动清单及复制；首页预览可切换三个证据场景。
- 保留真实/演示切换、历史恢复和缺配置错误。后端、费用授权及真实数据验收条件不变。
- 参考方向经用户批准：Dovetail / Condens（工作台结构）、Looppanel（证据关联）、PickFu（验证建议）、VOC.AI（电商语境）。设计规范记录在 `DESIGN.md`，操作回归位于 `tests/browser/`。

## 待完成与第三阶段

2026-12-01 真实分析入口修复：演示模式遇到自定义输入时可保留商品与卖点切换真实模式。公开预览仍默认禁止付费调用；仅设置非空 `LIVE_ACCESS_TOKEN` 后，预览快照才能与显式启用的真实服务共存。`POST /api/analysis`、`POST /api/amazon/search` 和 `POST /api/model/check` 共用访问码校验，前端仅在内存中保留访问码。服务端供应商密钥不进入浏览器。

托管启用需要配置 Bright Data 密钥、现有模型配置、`ALLOW_DATA_COLLECTION=true`、`ALLOW_MODEL_CALLS=true`、独立访问码与明确的评论/采集预算上限。配置前需用户确认凭证传输及费用。模型连接检查执行一次固定空样本请求，输出上限512 Token，不构成市场分析验收。Amazon 登录限制仍可能导致零评论；无可用评论时不调用模型生成市场结论。Render 免费实例的本地 SQLite 预算会随实例重建丢失，不能代替供应商账户侧消费上限。

真实凭证、账户额度与费用批准、真实单商品采集验收、字段稳定性统计、真实模型语义/翻译评测、DE评论实测及评论公众展示许可确认尚未完成。已部署 Render 免费演示；没有用户登录或分布式任务系统。

知乎当前已接入同伴提供的只读 L2 历史快照。下一阶段仍需取得官方允许的 API/数据授权、补齐原始响应并验证实时适配器；不以从业经验替代消费者反馈，不能把当前快照展示视为实时调用已验收。
