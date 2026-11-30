# 从一个具体任务开始

无需先承诺完成整个开发阶段。在对应 Issue 评论认领范围即可。任务状态只在 [ROADMAP](../../ROADMAP.md) 维护，Issue 承载讨论、认领及验证证据；下面的任务说明是发布时范围。

| 任务 | 参与门槛 | 讨论入口 |
| --- | --- | --- |
| EXP-02-01 · 10组中文读法样例 | 无需GPU，适合内容贡献者 | [Issue](https://github.com/leongaooo/daily-media-lab/issues/1) |
| REP-04-01 · 无GPU单元测试CI | Python与GitHub Actions | [Issue](https://github.com/leongaooo/daily-media-lab/issues/2) |
| EXP-02-02 · 手机字幕反馈 | 无需编程，真实设备或注明模拟 | [Issue](https://github.com/leongaooo/daily-media-lab/issues/3) |
| REP-02-01 · 独立Windows/CUDA复现 | 已有NVIDIA设备，无需购买硬件 | [Issue](https://github.com/leongaooo/daily-media-lab/issues/4) |
| EXP-01-01 · 单张原创SVG | Python/Pillow与合法字体，无需付费API | [Issue](https://github.com/leongaooo/daily-media-lab/issues/5) |

读法、字幕反馈、单张SVG为 `good first issue`；CI及独立机器复现为 `help wanted`。每项仅覆盖对应父任务的一部分。维护者可协助后续GPU合成或入片检查，贡献者如实说明自己完成的验证。

## EXP-02-01 · 中文读法

入口为 `skills/news-to-video/references/project-format.md`。在 `examples/pronunciation/` 新增 README 与 `samples.json`，至少 10 组 `id/text/spoken/reason`。覆盖 API、Web3、v1.2.3、12.5%、日期、整数和小数，保持原意并说明读法。用 `python -m json.tool` 检查 JSON。

## REP-04-01 · 自动回归

入口：`skills/news-to-video/assets/requirements.txt`、`scripts/test_*.py`。新增 `.github/workflows/python-tests.yml`，选择一个实际可运行的OS/Python组合，在main推送与PR时执行现有 `python -m unittest discover -s scripts -p 'test_*.py'`。明确工作目录，完整运行测试，失败返回非零。只读权限，无私有凭据，不下载模型、不装Qwen/torch/Remotion，不调用付费生图。提供真实Actions链接及环境，同步CONTRIBUTING本地命令。该任务不涵盖REP-04全部依赖锁。

## EXP-02-02 · 字幕观察

入口：`previews/editorial-silent.mp4`（18秒，无私人声音）、`previews/README.md`。在 `docs/feedback/` 提交一种设备的记录：设备/播放器、方向、显示尺寸、至少3个时间点截图及字幕原文。正常案例也可，不必制造问题。区分换行、字号、对比度、遮挡、显示过短等观察并提建议。说明真实手机或桌面模拟；截图去除通知和账号信息。不将独立WAV与历史视频拼成同步证据，不宣称WCAG认证或群体研究。本次先收集反馈，不重写布局。

## REP-02-01 · 新机器复现

按[开始使用](../GETTING_STARTED.md)和[两镜样例](../../examples/main-reproduction/README.md)在另一台 Windows 机器上从安装跑到静音字幕产物。有授权参考时，可额外按 [B 版声音配置](../../skills/news-to-video/references/public-voice.md)记录 NVIDIA/CUDA、模型、语速和带声结果。提交脱敏环境、验证和失败记录。

## EXP-01-01 · 原创SVG

按[SVG 规范](../../skills/news-to-video/references/svg-standard.md)和 `scripts/svg_to_png.py --help` 绘制“冻结干声 → 实测句级 cue → 连续字幕”。交付 SVG、PNG、转换报告、命令及字体来源。使用有公开许可的素材。

[贡献规范](../../CONTRIBUTING.md) · [新建Issue](https://github.com/leongaooo/daily-media-lab/issues/new/choose)
