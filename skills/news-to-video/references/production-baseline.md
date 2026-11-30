# 新闻视频制作主线 main

main 是日更与升级的唯一主线。`scripts/production.py` 负责新一期与旧片复验。`production.py probe` 和正式成片回执显示主线名 `main` 及基线版本。基线版本由生效指针选定，每期成片修订号随该期交付记录。领域技能提供核验过的新闻及证据包。

公开与本机的 main 新配音均使用 B 版男声 `b-male-v1`，以 1.15 倍生成干声并按原速播放冻结文件。正式回执记录 `selected_voice`。[声音配置](public-voice.md)

## 日常制作

1. 通过 `episode.py` 将编辑包、计划和最终稿登记到新一期。编辑时保留新闻、证据与声明 ID，锁稿前切好语义短句。
2. 用稿件节奏和预计时长编排[关键幕集中审片](editorial-handoff.md#关键幕集中审片)。按成片顺序提供连播、每幕标注构图和粗动态，影响判断的视觉部分做到接近成片。无正式配音时，可直接拼接 Blender 或二维工具导出的静音镜头。用户按自己的节奏反馈，明确放行当前版本后直接进入正式制作。
3. 并行开展视觉精修与正式配音。需要新配音时运行 `production.py new --episode EPISODE --project PROJECT --freeze --runtime RUNTIME`，读取已启用基线并输出干声、实测 cue、冻结回执及可复制到项目的 voice 配置。已有同一期合法冻结干声时，用 `external_final` 及原音频身份、实测 cue 和冻结回执直接接入，保护原文件。
4. 冻结后按实测 cue 校准镜头、动作、字幕和尾音。由技能完成带声技术预演和声画自验，登记[日更成片回执](editorial-handoff.md#日更成片回执)，并按实测帧区间及证据封存用于正式合成的 `narrative_manifest`。
5. 运行 `production.py new --episode EPISODE --project PROJECT --output OUTPUT --runtime RUNTIME`。入口复核锁稿、证据、基线的声音和短字幕条件，验证母版和完整解码，写出 MP4、SRT 及 production-receipt.json。下次新一期运行时重新读取已启用基线，节目和项目无需指定版本。

IDC 日更在步骤 1 标明片头进入正文、正文进入尾幕的视觉锚点和首条引导字幕，在步骤 4 用实测 cue 检查两处声画连续性，在步骤 5 复查编码片。创作与验收按[栏目衔接](daily-editorial-workflow.md#栏目片头正文与尾幕的衔接)执行。

## main 升级复验

运行同一入口的 `revalidate`。使用原 episode 及新的可编辑项目和输出目录。入口核对旧成片内容身份。已启用基线默认适用。升级评审可使用候选工作区中随入口提供的文件，传入 `--baseline FILE --baseline-sha256 SHA256`。项目以原计划和证据为依托重剪，保留原期稿件、采用记录与交付。复验回执绑定该期 ID、revision、新项目、基线、干声、cue、封存母版回执和编码产物。

`render.py` 是合成后端。正式新作和复验从 `production.py` 进入。带声技术预演可显式调用 `render.py --backend-only`，其编码回执标明预演或复现用途。`render.py --picture-only` 是从已冻结原声和封存母版派生的内部画面对照。合成回执核验画幅、音频、字幕及解码。画面中的事实、切换节奏、读音和跨设备听感通过实际看片和试听判定。候选启用与公开同步走 `scripts/upgrade.py`，所需验收绑定已交付媒体的内容身份。

## 视觉精修校验

IDC 及含 IDC 的合期项目在信息绘制时确定关键镜头，在项目中登记 `visual_refinement.shots`。每项写 `shot_id`、`mode` 和 `asset`。二维写 `2d` 与 SVG、React 或实际生成图形的 Python 源路径。三维写 `3d` 与 Blender 源路径。混合镜头可为同一个 `shot_id` 分别登记两个模式。路径相对于正式镜头清单，分别列入镜头 `source` 或 `dependencies`，三维 Blender 场景是镜头主源。

在 `animatic_review_receipt` 引用最终带声样片回执。样片镜头使用正式镜头 ID，按冻结声样本区间截取同一批封存帧，在 `observations` 记录实际可见的内容和变化。修改图形、模型或镜头后重新核对相关片段。合成入口核对基线、冻结声、样片、源文件身份、选中镜头的帧区间和封存像素身份。只有题材不需要空间表达且用户没有要求三维时，使用 `visual_refinement.three_d_omission_reason`。其他题材可以显式启用同一校验。

样片编码报告绑定实际消费的镜头清单和封存回执。早期报告缺少这两项时，重新编码带声样片以登记身份。程序检查文件身份和时序。制作侧检查二维与三维各自承担的作用、实际画面和视觉改善，用户确认按对应版本登记。

统一入口负责选择基线。迁移旧工程时移除项目内的 `baseline_id`、`baseline_version` 和 `production_binding`，改用当前项目的镜头清单和有声样片回执。

## 历史项目

旧 v1 构图与 v2 对象舞台保留原工程和回执，用于研发比较、回归与显式复现。参照[可执行视觉契约](executable-visuals.md)、[对象舞台](object-stage-v2.md)和[Editorial](remotion-editorial.md)。复现归档的旧模板日更时另建内部目录，使用 `render.py --backend-only --legacy-reproduction`。研究旧项目得到的改进，通过 main 的候选和升级入口进入日更。
