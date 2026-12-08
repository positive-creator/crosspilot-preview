# 商探AI

跨境电商商业决策助手。从消费者评论中整理需求线索，以原文证据支持产品改良与验证计划。

[打开体验站](https://shangtan-ai-preview.onrender.com/workspace?demo=1)

## 当前功能

- 单商品 CSV 评论导入与有明确标记的合成示例。
- 本地规则归类、程序计数与原文引用；配置模型后可主动使用 AI 建议。
- 免费预览、明确标注的模拟解锁、完整报告、下载、回看与删除。
- 健康检查支持 GET 和 HEAD，已配置五分钟外部监测。

所有样本结论仅描述输入数据，不能代表市场整体或预测收益。支付尚为模拟流程，没有真实扣款。

## 部署

此分支 `shangtan-ai-vibe-pay` 仅部署到 `shangtan-ai-preview`。仅保留分析工作台与我的报告，旧页面统一转到当前产品。不得推送到原服务使用的 main 分支。

模型配置：LLM_API_URL、LLM_API_KEY、LLM_MODEL。密钥仅存新服务环境变量，不进入代码或浏览器。不配置时使用本地规则。

## 开发

前端 Nuxt / Vue，后端 FastAPI；前端构建 `npm run build`，检查 `npm run typecheck`。商探 API 测试 `python -m pytest backend/tests/test_shangtan.py -q`。

体验数据使用独立的短期 SQLite；最长保留七天，免费实例重建可能提前清空。不能用于持久化真实付费订单。
