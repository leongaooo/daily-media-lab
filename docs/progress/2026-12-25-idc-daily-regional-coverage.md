# EDIT-154 · 数据中心日更的国内外选题

从北京时间 2026 年 12 月 26 日起，常规 IDC／AIDC 及同类数据中心日更新成片按计划的节目日期启用。同一期至少各有一条国内（中国）与国外独立新闻，事件地域由原文支持。先查双方近 48 小时的一手原文，缺侧扩查近七天并标注原始日期，仍缺则报告缺口。确认稿、明确单题委托、独立文本和旧期复验沿各自路径执行。

- [IDC 采编入口](../../skills/idc-compute-news-digest/SKILL.md#常规日更新成片的国内外选题)按事发项目或直接涉及市场判断地域，并合并同事件报道。[IPTC 新闻位置示例](https://iptc.org/std/NewsML-G2/guidelines/#located)区分内容制作地与报道对象所在地。[Supplygraph 已合并的新闻聚类 PR](https://github.com/snehabasker/supplygraph/pull/1)展示改写标题后仍可能是同一事件。本项目沿用原有事件身份和编辑核对。
- [视频日更入口](../../skills/news-to-video/references/daily-editorial-workflow.md#idcaidc-常规日更地域覆盖)用编辑计划日期启用校验。[证据包](../../skills/news-to-video/references/editorial-handoff.md#编辑包)保留事件地域与证据引用。`episode.py init` 在创建清单前核对两侧，`editorial_locked` 用口播主张引用再核对一遍。两条新闻同一期剪辑，沿用关键幕放行、实测字幕和发布授权。
- 在两版技能根目录用已有渲染侧依赖运行 `python -m unittest discover -s scripts -p 'test_*.py'`。本机 239 项和公开工作副本 228 项通过，含日期边界、两侧、单侧、跨包转载、无地域证据、锁稿删侧、确认稿、明确单题、Web3，以及既有制作回归。公开 OPS 另有 2 项通过。在公开工作副本运行 `git diff --check`。
- 本轮新增实例是合成编辑夹具。首期真实双地域内容、受众变化及独立新机安装仍待验证。
