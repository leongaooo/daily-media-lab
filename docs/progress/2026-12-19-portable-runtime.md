# 2026-12-19 · 独立运行目录迁移

任务 OPS-PORTABLE-RUNTIME。调整技能的运行指引，使用可配置的运行文件及独立媒体根。适配涵盖 Windows 虚拟环境命令入口、受保护文件身份、跨日清理范围和切换验证。公开源码与样例维持各自的配置优先级。

本机验证用迁移后的解释器读取受保护的节目状态，核对 SHA-256 后解析启用的 main。使用迁移后的 motion-showreel、系统 Chrome 和同目录的 FFmpeg 实际编码一段独立的 1920×1080、24 fps、12 帧 H.264 样例。FFprobe 核对帧数，FFmpeg 完整解码。

隔离公开工作副本运行以下针对性检查。17 项通过。

    python -m unittest test_media_storage test_cross_day_storage test_idc_bookends
    git diff --check

检查覆盖公开副本现有的存储范围与栏目包装回归。本次公开适配未复跑完整的 Windows／Blender 两镜安装样例。公开变更仅含文档，保留现有 CI 流程和媒体。运行配置、权重、声音参考和当期作业位于仓库外。
