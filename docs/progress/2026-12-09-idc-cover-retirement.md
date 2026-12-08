# 2026-12-09 · IDC 日更封面范围退役

## 目标

从北京时间 2026-12-09 起，IDC 日更按横屏节目流程交付。此前的本机手机竖屏封面扩展已退役，公开副本同步历史回执的只读兼容。

## 定向检查

- 公开 `origin/main` 已无 `cover_contract.py`、`cover_template.py`、`render_daily_cover_assets.py`、封面专用 PNG、`deliver --kind cover` 分支和对应封面评测。
- 历史节目清单中已登记的封面产物和随附回执按文件身份核验。历史封面交付类型无法追加交付或登记采用。公开兼容测试使用临时合成夹具。
- 横屏场景图片裁切沿用项目字段 `editorial_image_fit` 的 `cover` 值。

## 证据边界

公开副本的节目回执回归命令为 `python -m unittest discover -s skills/news-to-video/scripts -p test_episode.py`。测试核对历史文件身份、被修改的随附回执以及写入拒绝。回归使用合成夹具。本机媒体环境运行公开副本的全部 Python 回归，共 208 项通过。首次推送的资产检查、Python 回归和静音制作复现通过 GitHub Actions。
