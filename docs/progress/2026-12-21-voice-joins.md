# AUDIO-151 · 2026-12-21 新配音句间衔接

北京时间与锁定发布日均达到 2026-12-22 后，production.py new --freeze 为新候选启用 smooth-v1。render.py 和 voice_join.py 按实测声音边界补足停顿，保护起音与连读组，按采样数计算末帧。旧试听稿按原身份确认，冻结母版保持原样。具体规则见[音频制作](../../skills/news-to-video/references/audio-production.md)。

## 验证范围

在维护机分别运行以下命令。

~~~sh
python -m unittest discover -s skills/news-to-video/scripts -p 'test_*.py'
python -m unittest discover -s ops -p 'test_*.py'
~~~

维护源制作测试通过 230 项。公开副本制作测试通过 219 项，另通过 2 项运维测试。test_voice_review.py 覆盖模拟跨日、候选隔离与确认、停顿、起音、连读和冻结时码。评测 151–153 已检查 JSON 与文件引用。

维护机使用 19 段既有干声缓存对照获认可的 D 版样段所在音轨。两轨均为 24 kHz、957427 个采样点，主语音逐样本一致。自动起音判断与量化带来细微差异，全轨差值均方根约 −90.56 dBFS。仅公开文字记录，未分发声音或私人配置。

听感确认限于对照中的 D 版片段。下一期仍须原速复听完整新候选，特别检查句尾、擦音、慢起音与句间低声。没有执行独立新机器安装或验收新一期成片。
