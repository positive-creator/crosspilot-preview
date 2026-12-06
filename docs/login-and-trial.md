# 登录、公开体验与出海主题

更新：2026-12-04。本轮实现已上线，正式环境登录、刷新保持会话、权限控制与退出均已验收通过。既有真实模型分析、知乎检索与结果回看能力保留。

## 页面与体验流程

`/login` 参考用户提供的 [居中登录页面](https://jiulingzhen.onrender.com) 及已查看的 `backend/data/reference-login.png`，采用居中用户名/密码卡片，延续 CrossPilot 深海蓝与青绿。支持密码显示切换、错误提示与公开测试号一键填入；首次 hydration 完成前禁用表单，避免提前输入被 SSR 状态重置。登录后导航显示角色及退出入口，原访问码输入框隐藏，测试用户无需另找访问码。

公开体验凭据：用户名 `demo`，密码 `CrossPilot2026!`。这是页面明示的公开测试号，不是私钥。所有者用户名为 `owner`，密码仍为原网站所有者访问码，其值不记录、不公开。

登录保持8小时。匿名用户仍可查看页面、模拟演示与已保存结果；当前没有强制登录墙，也不承诺多租户数据隔离。首页新增出海路径条和登录 CTA，导航提供真实登录、角色与退出状态。

## 会话与试用边界

`backend/app/auth.py` 使用 HMAC 签名 cookie；配置所有者访问码时以其作签名密钥，服务端验证签名、角色与有效期，拒绝伪造或过期会话。Cookie 为 HttpOnly、SameSite=Lax，生产环境开启 Secure。前端不将 token 存入 localStorage，供应商私有 API key 不发送到浏览器。既有所有者 Bearer 访问方式兼容，cookie 鉴权与跨域 POST 防护保留。

测试角色可提交真实评论导入 AI 分析、使用知乎检索、调用模型检查和查看结果；自动 Amazon 采集及商品搜索拒绝。真实 AI 体验为所有测试用户共享的每日30次（Render环境变量 `DEMO_MODEL_DAILY_LIMIT=30`；未配置环境默认3次），按 UTC 日期在 SQLite 计数，请求前预留，失败不退回。测试界面隐藏模型检查按钮，避免正式分析前提前消耗体验次数；接口权限与界面可见性分别控制。知乎检索仍受自身启用状态、缓存和预算限制。

免费实例重建可能丢失本地试用计数，因此共享日限不是供应商硬账单限制。公开测试登录不会暴露所有者访问码，也不提供所有者权限。

## 地图资产与视觉边界

登录页使用真实陆地轮廓 SVG，产物为 `app/assets/images/world-land.svg`。地理数据来自 [Natural Earth 110m land GeoJSON](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson)，依 [Natural Earth 使用条款](https://www.naturalearthdata.com/about/terms-of-use/) 属于 public domain。

地图上的出海路径采用同一坐标空间绘制，仅说明中国品牌与美国、欧洲目标市场的关系，不是真实航运线路、实时运输数据或已验证销售网络。深海蓝登录背景与青绿路径是现有品牌的场景延伸，研究工作台继续使用中性白灰阅读表面。

## 验证与复核记录

新增6项后端认证安全测试，加上既有94项，共100项通过；桌面与移动端共16项登录、知乎、真实入口流程通过；TypeScript 检查通过，最终生产构建通过。独立 finish reviewer 已通过，无 material finding。

另在本机通过 Nuxt 与 FastAPI、未使用 mock 的实际 UI 验证登录 → HttpOnly cookie → `role=demo` → 退出，全程0次供应商调用。部署后还在正式站点完成无 mock 浏览器登录、刷新与退出验证，Secure/HttpOnly cookie 有效，登录后访问码字段不再显示；测试账号自动采集请求返回403，导入接口先通过会话鉴权再执行输入校验，既有真实 AI 结果 GET 返回200，全程未调用供应商。

本轮界面截图位于 `backend/data/login-ui/desktop-login.png`、`mobile-login.png`、`desktop-signed-in.png`、`mobile-signed-in.png`。代码提交2d0f411已部署为 live，运行错误日志为空。
