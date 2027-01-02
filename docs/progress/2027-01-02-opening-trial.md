# EDIT-158 · 2027-01-02 · 开场试验

[四周流程](../../skills/news-to-video/references/daily-editorial-workflow.md#四周开场试验)与[单条文字模板](../../skills/news-to-video/references/idc-aidc-trend-entry.md)由技能入口引导。使用者明确启动后，先保留现版，再分别观察首句和首镜，最后复测。

用例 159 演练日表、首句早于事实结束、冻结稿及同时更换封面的请求。原有 JSON 校验仅适用于结构化记录。下一步以实际发布版本在 24 小时和 7 天人工采数，播放改善尚未验证。

在 skills/news-to-video/scripts 下运行 `python -B -X utf8 -m unittest test_daily_editorial test_idc_opening_title`，15 项通过。已检查用例 159 的引用及空白模板。试验分轮由编辑人工执行，不包含自动判定或新机器验证。
