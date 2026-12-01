# 真实分析验证记录

日期：2026-12-01（北京时间）。用户已明确同意将本地 Bright Data 密钥用于既有 Render 服务，并启用采集和模型调用，先验证最多2条评论。

## 已生效配置

服务 `crosspilot-preview`：数据源已配置、模型已配置、采集与模型开关开启；POST 操作需要独立访问码。每次最多2条评论，本地月度采集预算5 Credits。供应商密钥未进入前端或仓库。访问码仅存于被 Git 忽略的本机文件，前端只在内存中使用。

Render 免费实例的 SQLite 在重建时可能丢失，本地预算不能代替供应商账户消费上限。

## Amazon 实测

一次任务：`d9416ce9-cf69-4cc1-8907-a934a635365a`，商品 `B08S35399Y`，美国站，请求上限2条评论。商品快照成功；评论任务在本地等待上限内未完成，返回 `PROVIDER_JOB_TIMEOUT`。没有重复提交采集。

随后通过 Bright Data 只读管理接口下载同一评论快照 `sd_mx43flkl1cvud4zgwk`，确认返回1条错误记录：`error_code=blocked`，提示 `Sign in to see customer reviews.`。有效消费者评论为0，不构成市场分析成功验收。

当时本地预算账本记录3 Credits预留，已返回1条商品资料。这不是实际扣费结论，须核对供应商账单。部署可能丢失运行时任务，排障输出已导出到本机被忽略的 `backend/data/`。

## 通义千问实测

当前模型 `qwen3.8-max-0902`，实际请求接口主机为 `https://dashscope.aliyuncs.com`。固定空样本连接检查返回HTTP403；供应商响应内容指向免费额度限制。尚未通过真实模型调用验收，不能标记可用。

错误诊断只输出已知错误码、受控中文提示及接口主机，不回显供应商原始错误消息、密钥、请求内容或完整接口URL。

已打开百炼控制台，浏览器显示未登录。需账号所有者登录后核对当前模型额度及“免费额度用完即停”设置；未自动充值、购买套餐或批量更改模型设置。

官方说明：[免费额度及用完即停](https://help.aliyun.com/zh/model-studio/new-free-quota)，[Bright Data 快照管理](https://docs.brightdata.com/api-reference/scrapers/management-apis/get-snapshots)。

## 后续处理

用户登录后确认旧模型免费额度为0，并选择改用有免费额度的模型。现已切换 `qwen4-max`，切换前剩余1M Token、到期日2027-02-14，并开启该模型免费额度用完即停。网站的固定连接检查已真实返回HTTP200。这只验证模型连接，不代表市场分析完成。

用户自行登录Amazon后，当前浏览器可以查看评论；登录会话不会自动传递给Bright Data。新增受相同访问码保护的 `POST /api/analysis/import`，只接收明确的商品、站点、评论ID及无临时参数的评论永久链接。不同ASIN、站点、登录URL、空正文及超限输入会被拒绝。导入路径只调用模型，不触发Bright Data；去重、引文校验和小样本门禁继续生效。

导入记录显式标为 `amazon_browser_import`，前端显示“登录浏览器导入”，不标成Bright Data采集。只传输选中的评论原文及来源元数据；不导入浏览器会话、用户名、账户信息、CSRF令牌或登录页面。
