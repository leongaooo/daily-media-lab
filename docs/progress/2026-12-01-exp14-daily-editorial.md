# EXP-14 日更编辑接入

2026-12-01 · 负责人为本批集成会话。

## 实施

在现有日更计划中确定具体切入点，用原始材料解释动作到结果之间的机制。规模数字服务解释。结论仍待确认时保留推断归属和下一项可查证据。制作侧先审并修订，用户只需处理仍待判断的具体问题。入口、编辑流程和价值评估见[媒体技能](../../skills/news-to-video/SKILL.md)与[日更编辑工作流](../../skills/news-to-video/references/daily-editorial-workflow.md)。评测用例 130–131 约定新稿、送审与确认稿的处理。

## 验收依据

本机以 GKE TPU 动态切片材料试写。从训练与推理作业需要不同规模的资源切入，解释固定节点池为何可能重建，以及按需切片如何改变调度。制作侧先审并提炼三处措辞，用户确认修复及试稿通过。修订版沿用现行节目流程，通过计划、证据包、锁稿及节目身份验证。两份公开来源为[产品说明](https://cloud.google.com/blog/products/containers-kubernetes/gke-dynamic-slicing-on-tpus)和[产品文档](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/dynamic-slicing)。

复核使用 `daily_editorial.py validate-plan`、`episode.py validate-package` 和 `episode.py verify`。日更计划与节目契约单测分别运行 `test_daily_editorial.py` 与 `test_episode.py`。用户认可覆盖文字试稿。成片观看和目标观众复述留待实际节目验证。制作沿用基线 `2026.12.01-1`。
