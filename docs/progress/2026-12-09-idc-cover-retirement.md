# 2026-12-09 · IDC 日更封面范围退役

## 目标

从北京时间 2026-12-09 起，公开 `news-to-video` 只保留横屏视频制作和已有通用图片能力。维护者本机的 IDC 日更手机竖屏封面扩展不进入公开副本。

## 定向检查

- 公开 `origin/main` 已无 `cover_contract.py`、`cover_template.py`、`render_daily_cover_assets.py`、封面专用 PNG、`deliver --kind cover` 分支和对应封面评测。
- 本次公开提交只增加范围记录和双语入口说明，没有引入本机作业、封面 PNG、封面回执或私有运行配置。
- 保留 `image_fit=cover` 作为横屏场景图片裁切能力。它属于通用画面输入，不是手机封面流程。

## 证据边界

公开副本的文档与代码检查通过后，才能说明公开入口没有这项扩展。它不等于历史成片重新复验、手机实机验收、用户视觉认可或独立新机器复现。

## 提交范围

本记录与 `skills/news-to-video/CHANGELOG.md`、中英文 README 和 `docs/HANDOFF.md` 同批提交。远端提交和网页内容须在推送后再次核对。
