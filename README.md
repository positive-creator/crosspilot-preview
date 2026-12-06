# 看山出海

**把知乎上的一个观点，变成可以用海外消费者反馈检验的问题。**

[评委一键体验](https://crosspilot-preview.onrender.com/workspace?judge=1) · [网站](https://crosspilot-preview.onrender.com) · [设计规范](DESIGN.md)

## 评委体验

1. 打开评委链接，点击「评委一键体验」，无需填写账号。
2. 确认预填的问题「容量更大是否更适合短途出行？」。
3. 使用已保存的真实 Amazon 评论，点击「用真实评论开始 AI 验证」。
4. 查看原文、中文译文、立场与缺口，再进入「形成讨论」。

公开测试账号：`demo` / `CrossPilot2026!`，只授予受限测试权限。

评委路径复用有原始来源和采集时间的 **2 条真实评论**，点击分析会请求真实 Qwen 生成新结果，无需评委登录 Amazon。已有结果可以回看。缓存不是实时新抓取，界面展示原采集日期；小样本不能代表市场整体。

## 产品流程

| 阶段 | 用户操作 | 系统功能 |
|---|---|---|
| 找观点 | 阅读并勾选知乎来源 | 官方检索、链接识别、保留来源 |
| 确认问题 | 核对概括、问题和目标市场 | 生成简短候选问题，允许人工修订 |
| 对照证据 | 选已有真实资料，或指定 Amazon 商品 | 自动采集、清洗去重、Qwen 逐条判断和翻译 |
| 形成讨论 | 核对证据和验证计划 | 讨论草稿、访谈问题、A/B 文案与行动清单 |

「我的研究」保留浏览器中的研究进度和任务引用；「资料库」提供同伴贡献的历史中文经验及监管线索。知乎观点是问题背景，不混入消费者评论支持率。讨论草稿需人工复核与复制，系统不会自动发帖。

## 能力与边界

- 线上当前配置 Qwen `qwen4-max`，密钥仅存服务端。无有效评论或模型失败时明确提示，不生成模拟结果。
- Amazon 通过 Bright Data REST 接口采集。新商品仍可能受登录、超时和预算限制，不能保证所有商品都有评论。已有真实评论缓存是评委稳定入口，导入为补充路径。
- 其他公开 Amazon 站点仅在允许范围内尝试，保留实际采集站点；跨站评论只作探索，不形成目标站点偏好结论。
- 引文必须能逐字定位，评论 ID 必须完整匹配。统计由服务端生成。去重后明确支持/反对样本不足 30 条时，不形成支持或反对结论；即使过门槛，单商品非随机样本也不代表市场整体。
- 公开账号共享每日 AI 次数，线上配置 30 次；知乎新检索独立限额 3 次，同词优先缓存。实时余额以界面为准，每日北京时间 08:00 重置。次数不是供应商余额。
- 黑客松 MVP 使用 Render Free，可能冷启动；SQLite 与本地历史不是多租户持久化系统，请另存重要研究。
- `/embed` 提供紧凑视图及知乎域名嵌入策略，不表示知乎已提供正式入口或完成官方嵌入。

## 技术与目录

Nuxt 4 / Vue 3 / TypeScript + FastAPI / Pydantic / SQLite。Nuxt 同源代理连接内部 API；HttpOnly 签名会话保护研究入口，所有者与测试角色分离。外部调用有授权开关、日限额、记录预算、缓存及冷却。

| 目录 | 内容 |
|---|---|
| app、server | 四步工作台、登录、项目与资料库、同源代理 |
| backend/app | 采集、清洗、模型、证据校验、会话和预算 |
| backend/companion、reference_data | 同伴模块、历史资料及上游许可 |
| tests、backend/tests | 前后端与桌面/手机浏览器测试 |
| docs | 产品、接入及带日期的验收记录 |

## 本地运行

需要 Node.js 24+、Python 3.12+。

```powershell
npm ci
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r backend/requirements-lock.txt
Copy-Item backend/.env.example backend/.env
# 终端一
npm run backend:dev
# 终端二
npm run dev
```

打开 `http://localhost:3000`。前端通过 `NUXT_API_BASE` 连接 API，默认 `http://127.0.0.1:8000`。

示例文件只有空凭证。真实 AI 需自己的 `MODEL_API_KEY`、可用模型及授权开关；自动采集需 `BRIGHTDATA_API_KEY`；知乎检索需 `ZHIHU_ACCESS_SECRET`。`LIVE_ACCESS_TOKEN` 是自设所有者访问密码，不能填供应商 API Key。

**公开仓库不分发线上密钥、私人评论快照、浏览器会话及 Render 环境变量。** 克隆后不会自动拥有线上额度和缓存；自己的部署需要自己的凭证与有权使用的来源。线上私有快照通过部署环境注入，保留来源和日期。

```powershell
npm test
npm run test:backend
npm run typecheck
npm run build
# 先启动本地前后端，配置测试所有者密码后分设备执行
npm run test:e2e -- --project=desktop --workers=2
npm run test:e2e -- --project=mobile --workers=2
```

浏览器测试夹具标注 SYNTHETIC，仅用于测试，不进入生产界面。按设备分批运行，避免触发每分钟登录保护。测试所有者需要本地 `LIVE_ACCESS_TOKEN` 与 `E2E_OWNER_PASSWORD` 一致。

## 部署与来源

Docker 同时运行 Nuxt 与内部 FastAPI，入口 `scripts/serve.py`，健康检查 `/api/health`。生产密钥通过托管平台 Environment 配置，不进入仓库或前端包。

同伴来源及许可见 [UPSTREAM.json](reference_data/UPSTREAM.json)。对应 MIT、CC0 声明保留。旧验收文档是开发历史，当前能力以本页及线上状态为准。
