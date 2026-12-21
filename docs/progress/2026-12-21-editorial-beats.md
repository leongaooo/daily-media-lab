# EDIT-148 · 编剧首审与分镜连续性

2026-12-21 更新 [技能入口](../../skills/news-to-video/SKILL.md)、[制作侧首审](../../skills/news-to-video/references/daily-editorial-workflow.md#剧本诊断与叙事节拍)和[分镜导演](../../skills/news-to-video/references/visual-director.md#从节拍到分镜)。沿用一次关键幕送审。

按[用例 148–150](../../skills/news-to-video/evals/evals.json)逐项走读，以下为虚构输入的处理示例。

- 148 只诊断。送测只能支持“样品已送测”。量产和订单均缺证据，“重大”和“意义巨大”重复。建议删去评价，原稿保持不动。
- 149 两条短讯各一拍。“图书馆周六因维修闭馆。”画面停在公告的日期和闭馆范围。另起一镜，“另有一条交通消息，公交将增开夜班车。”不画通往图书馆的线路。
- 150 冻结后查影响。C2 对应 P2 的进度判断，S1 标题和 S4 装箱画面均可能暗示发货。标出两处及其相邻转场、对应口播和字幕，保留另一型号的 S3。待授权后再改，若时长变化则复核后续字幕、声音事件和尾帧。

在技能 scripts 目录运行 `python -B -m unittest test_daily_editorial test_episode`，24 项既有测试通过。以上走读与自动测试分开记录。未执行独立会话、跨机安装或成片制作。下一期用实际关键幕检查观众是否能分清已证实的阶段和未知项。
