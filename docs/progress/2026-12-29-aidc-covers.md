# EDIT-157 · AIDC 日更双标题封面

按北京时间的节目日期，从 2026 年 12 月 30 日起，常规 AIDC 双地域新片随片交付独立的横版和竖版 PNG。片内首帧、发布标题、历史复验与原有成片文件保持原样。

## 制作与交付

按[日更编辑工作流](../../skills/news-to-video/references/daily-editorial-workflow.md#aidc-日更双标题封面)为两条新闻各提炼 4～6 个字，最多 8 个字。编辑对照定稿核准关键限定词。正式合成后由制作侧运行 [aidc_cover_delivery.py](../../skills/news-to-video/scripts/aidc_cover_delivery.py)，核对节目、计划、新闻包、锁稿和视频身份，再用 [aidc_covers.py](../../skills/news-to-video/scripts/aidc_covers.py) 随片出图。制作侧检查单独的校样，时长占位不写入正式封面。

可在技能目录独立试排以下虚构标题。字体、底图及笔画蒙版已随仓库提供，见[素材说明](../../THIRD_PARTY_NOTICES.md)。

```sh
python scripts/aidc_covers.py --date 2026-12-30 --domestic 液冷招标 --overseas 园区拟扩建 --output-dir local-review/covers
```

## 验证范围

- 在两侧技能根目录运行 `python -m unittest discover -s scripts -p 'test_*.py'`，本机 262 项、公开工作副本 251 项通过。新增 12 项覆盖节目日期、适用栏目、单题与确认稿、历史复验、回执错配、视频被替换、短标题、尺寸、色彩及缩略图时长避让。
- 用合成节目回执和占位视频验证身份检查及成图。两侧相同输入的 1920×1080、1080×1920 及 790×265 校样逐字节一致。检查了 114×158、114×114 居中裁切和 160×90 等横版小图。按字数与版式检查普通短标题和 8 字边界，超过 8 字时返回编辑。
- 首期真实节目仍需复核事实阶段、可读性及两张封面链接。以上测试未覆盖真实平台展示或独立新机安装。
