# 公开产品演示页

`/demo` 按用户提供的影院页参考实现，继承 [DESIGN.md](../DESIGN.md) 的深蓝与银蓝系统。表面方向见 [.impeccable/surfaces/app-pages-demo-vue.md](../.impeccable/surfaces/app-pages-demo-vue.md)。此页只播放已有影片，不调用模型或检索。

紧凑品牌页头保留“进入工作台”，短标题与影片信息位于原生播放器上方。内容最大宽度 1320px，播放器占满内容宽度并保持 16:9；桌面章节四列，600px 及以下两列，摘要与页脚转为纵向。全局研究导航与页脚在此页隐藏。具体字号、圆角与间距是该表面的实现值，不新增全局令牌。

影片为 1080p、约 4 分 29 秒的正常使用流程，中文旁白与字幕包含于影片。播放器使用 metadata 预加载与 playsinline，不自动播放；封面为 `/media/kanshan-demo-cover.png`。四个按钮按编码章节跳转并请求播放：找观点（47.360秒）、确认问题（100.984秒）、对照证据（130.112秒）、形成讨论（211.375秒）。元数据尚未加载时保存待跳转位置；播放被浏览器阻止时提示使用原生播放按钮。章节轨为 `/media/kanshan-chapters.vtt`，另有从头观看入口。

媒体通过固定地址 `/demo-video` 提供，源文件为 `public/media/kanshan-product-demo.mp4`。`server/routes/demo-video.ts` 支持 GET、HEAD、单段字节 Range 与 416 响应；生产环境优先读取 `.output/public/media/`。加载失败提供重新加载和知乎观看入口，页脚保留项目链接与原片下载。仅 `/demo` 豁免页面登录，进入 `/workspace` 继续使用现有会话检查，研究页及 API 权限保持原逻辑。

2026-12-07 验证记录：独立收尾评审通过，无需修复；`tests/browser/demo.spec.ts` 在桌面与手机配置下共六项通过，覆盖公开播放、章节跳转、从头观看、横向溢出检查、失败恢复、受保护工作台跳转及 Range/HEAD 响应。类型检查与生产构建通过。此处记录交付验证结果，不代表影片内容中的研究结论已获验证。
