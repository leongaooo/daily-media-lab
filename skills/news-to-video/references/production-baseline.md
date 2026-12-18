# 新闻视频制作主线 main

main 是日更与升级的唯一主线。`scripts/production.py` 负责新一期与旧片复验。`production.py probe` 和正式成片回执显示主线名 `main` 及基线版本。基线版本由生效指针选定，每期成片修订号随该期交付记录。领域技能提供核验过的新闻及证据包。

公开与本机的 main 新配音均使用 B 版男声 `b-male-v1`，以 1.15 倍生成干声并按原速播放冻结文件。正式回执记录 `selected_voice`。[声音配置](public-voice.md)

## 日常制作

1. 通过 `episode.py` 将编辑包、计划和最终稿登记到新一期。编辑时保留新闻、证据与声明 ID，锁稿前切好语义短句。
2. 用稿件节奏和预计时长编排[关键幕集中审片](editorial-handoff.md#关键幕集中审片)。按成片顺序提供连播、每幕标注构图和粗动态，影响判断的视觉部分做到接近成片。无正式配音时，可直接拼接 Blender 或二维工具导出的静音镜头。用户按自己的节奏反馈，明确放行当前版本后直接进入正式制作。
3. 并行开展视觉精修与正式配音。需要新配音时运行 `production.py new --episode EPISODE --project PROJECT --freeze --runtime RUNTIME`，读取已启用基线并准备干声候选与实测 cue。按 [B 声连续性试听与冻结](audio-production.md#b-声连续性试听与冻结) 处理可疑段，再传 `--voice-review` 冻结已听候选并输出可复制到项目的 voice 配置。已有同一期合法冻结干声时，用 `external_final` 及原音频身份、实测 cue 和冻结回执直接接入，保护原文件。
4. 冻结后按实测 cue 校准镜头、动作、字幕和尾音。由技能完成带声技术预演和声画自验，登记[日更成片回执](editorial-handoff.md#日更成片回执)，并按实测帧区间及证据封存用于正式合成的 `narrative_manifest`。
5. 运行 `production.py new --episode EPISODE --project PROJECT --output OUTPUT --runtime RUNTIME`。入口复核锁稿、证据、基线的声音和短字幕条件，验证母版和完整解码，写出 MP4、SRT 及 production-receipt.json。下次新一期运行时重新读取已启用基线，节目和项目无需指定版本。

启用新闻内首尾基线时，IDC／AIDC 日更在步骤 1 设计新闻首帧、逐段问答和新闻末镜，在步骤 4 对齐冻结声及实测 cue，在步骤 5 [复查编码片](daily-editorial-workflow.md#idc-和-aidc-新闻内首尾)。固定包装基线仍复核两处切点。

## main 升级复验

运行同一入口的 `revalidate`。使用原 episode 及新的可编辑项目和输出目录。入口核对旧成片内容身份。已启用基线默认适用。升级评审可使用候选工作区中随入口提供的文件，传入 `--baseline FILE --baseline-sha256 SHA256`。项目以原计划和证据为依托重剪，保留原期稿件、采用记录与交付。复验回执绑定该期 ID、revision、新项目、基线、干声、cue、封存母版回执和编码产物。

`render.py` 是合成后端。正式新作和复验从 `production.py` 进入。带声技术预演可显式调用 `render.py --backend-only`，其编码回执标明预演或复现用途。`render.py --picture-only` 是从已冻结原声和封存母版派生的内部画面对照。合成回执核验画幅、音频、字幕及解码。画面中的事实、切换节奏、读音和跨设备听感通过实际看片和试听判定。候选启用与公开同步走 `scripts/upgrade.py`，所需验收绑定已交付媒体的内容身份。

## motion-showreel 日更合成

`2026.12.08-1` 起，日更正式合成使用 `motion_showreel`。`production.py probe` 显示实际读取的 `composition_engine`。`production.py revalidate --baseline assets/production-baseline.showreel-candidate.json --baseline-sha256 SHA` 在独立输出目录验证备选后端。已有节目、冻结声、证据、封存母版及栏目资产继续按原身份检查。

日更使用 [garden-skills 的 motion-showreel](https://github.com/ConardLi/garden-skills/tree/f2d7adeaf53dcce3d0eb19cbffe8c04f4c636c2a/skills/motion-showreel)。检出该提交后，在 `skills/motion-showreel/scripts` 用 `npm ci --ignore-scripts` 安装锁定依赖。调用时使用已安装的 Chrome，以及放在同一目录的 `ffmpeg` 和 `ffprobe`。在本机运行配置填写绝对路径 `motion_showreel_renderer`（上游 `scripts/render.mjs`）、`motion_showreel_dependencies`（上游 `scripts` 目录）、`motion_showreel_browser`、`motion_showreel_ffmpeg`、`ffprobe` 和已有 `font`。正式环境按相应节目准备授权声音和栏目资产。临时预演可用 `render.py --backend-only --visual-engine motion_showreel`。

日更合成消费 `narrative_v1` 封存帧与已编译投影。旧组件工程沿用版本锁定的 Remotion 复现入口，迁移到新后端的画面先封存为母版。切换依照下文的升级执行顺序。两种入口的验收与回执分别记载实际后端。

## IDC／AIDC 新闻内首尾基线

候选版本为 `2026.12.18-2`。新闻直接开场。末句及字幕结束后，IDC／AIDC 正式入口接入本期居中结束卡和尾奏。正式合成沿用 motion-showreel，使用本期冻结口播及短字幕。启用状态以 `production.py probe` 读取的实际指针为准。回查旧交付以原入口、基线身份和回执为依据。

正式项目在 `idc_editorial.first_sentence_end_cue` 填写首句最后一个冻结字幕 cue 的全片序号，从 1 起算。入口用该 cue 的实测音频结束时间核验 5 秒上限，结果写入制作和编码回执。项目采用新闻镜头内角标和尾音编排，省略 `idc_bookends`。制作侧仍需看片核对角标、首句是否兑现承诺、画面与字幕是否同步、以及末句实际交付的判断。

## IDC 正式交付的栏目包装

当已选基线启用 IDC 栏目包装时，含 IDC 证据包的正式新作和复验都通过同一个入口合成独立片头、正文和尾幕。放行后在带声预演中以 1× 看过两处交接，并以同样方法检查编码片。正文按原速沿用冻结口播和封存画面。SRT 与正文字幕整体对齐到片头后的实际起点。 正文从第 216 帧开始。2026-12-02 前的历史节目正式复验沿用原期首尾时长。

固定画面基线从受信任的栏目资产策略读取片头和尾幕。长期保存两段可编辑源及 1920×1080、24 fps H.264 MP4。片头固定 216 帧（9 秒），尾幕固定 168 帧（7 秒）。策略绑定资产 ID、文件、帧数和 SHA-256，成片回执记录策略和两段素材的身份，并逐帧比对合成画面。

项目的 `idc_bookends.opening` 和 `idc_bookends.closing` 只填写 `source_start`、`fade_in_seconds`、`fade_out_seconds` 和 `gain_db`。迁移时去掉这两段中旧的 `path`、`sha256`、`frames`，保留原配乐字段。受信任策略用 `schema_version: 1`、`asset_id` 和 `pictures.opening/closing`，每段包含相对策略文件的 `path`、`sha256` 和 `frames`。本机使用基线旁的 `idc-bookend-picture.local.json`，也可由维护者在独立 runtime 通过 `idc_bookend_picture_policy` 指定策略。栏目画面不包含新闻日期、当期卡片和当期互动题，相关内容由正文及发布文案承接。2026-12-02 之前的历史复验沿用原期片段和旧配置，日期取已登记的编辑计划。

维护者的本机发行使用单独管理的固定曲目配置。公开工作区在传入的 runtime JSON 中指定 `idc_bookend_music`，字段为相对 runtime 的 `path`、原始 WAV 的 `sha256`、`attribution` 与 `rights`。输入须是授权或原创的 48 kHz 立体声 WAV。也可以配置 [按节目日期轮值的曲库](audio-production.md#配乐调音台)。正式回执绑定曲源、两个切点、编码前后比较、移位 SRT 及切点抽帧。完整原速观看和分设备试听在看片时逐项记录。保留片头、尾幕的可编辑源及封存 MP4 供恢复。

正式交付消息从 `delivery_copy.headline` 复制标题。修订可通过 `revalidate --publish-title` 绑定已确认的标题。

启用居中片尾时，在项目的 `idc_editorial.closing` 填写当期 `subject` 和 `tracking`。追踪文案取自当期已确认稿件，在试片中一起核对。片尾使用本机已核验的轮值素材，公开工作区沿用运行配置的 `idc_bookend_music`，并可指定 `source_start_seconds`。重做已批准的配乐时可通过 `idc_editorial.closing.score_track_id` 选用同一首已登记曲目，常规新作按日期轮值。字体沿用项目或运行配置；可用运行项 `idc_tail_bold_font` 指定已安装的粗体。正式回执同时绑定锁定口播、字幕、结束卡和配乐输入身份。

## 升级执行顺序

1. 在隔离目录准备本机与公开候选，保留对应安装前置哈希及受保护文件。准备 IDC 和非 IDC 两个不同节目作默认入口的继承检查。
2. 使用候选目录的 `production.py revalidate --episode EPISODE --project PROJECT --baseline CANDIDATE --baseline-sha256 SHA --output NEW_OUTPUT`。复验另存，沿用锁稿与冻结声。执行适用正负回归及切点复核。 原素材只有审片预览、尚无正式交付时，新闻内首尾候选在隔离工作区启用候选指针，再以默认 `production.py new` 生成完整交付回执。原预览继续按原身份保留。
3. 私有升级计划绑定候选视频、SRT、正式回执和待验证事项。执行 `upgrade.py validate PLAN --receipt CHECK`。提交公开候选分支的允许内容并核对该提交的回归。
4. 用户明确认可该计划和候选媒体后，把计划、MP4、SRT、正式回执的 SHA-256 写入该次认可记录。执行 `upgrade.py activate PLAN --acceptance ACCEPTANCE --receipt INSTALL`，再执行 `upgrade.py verify PLAN --receipt VERIFY`。工具按两侧锁和恢复日志安装，末尾写入生效指针，并实际从两侧默认入口复验。失败时由原计划的激活路径恢复，核对已有或后续修改后再继续。
5. 核对公开 Git 提交和默认分支上的 CI。正式新作由 `production.py new` 读取当前指针。已交付片的认可保存在原交付身份下。

## 视觉精修校验

IDC 及含 IDC 的合期项目在信息绘制时确定关键镜头，在项目中登记 `visual_refinement.shots`。每项写 `shot_id`、`mode` 和 `asset`。二维写 `2d` 与 SVG、React 或实际生成图形的 Python 源路径。三维写 `3d` 与 Blender 源路径。混合镜头可为同一个 `shot_id` 分别登记两个模式。路径相对于正式镜头清单，分别列入镜头 `source` 或 `dependencies`，三维 Blender 场景是镜头主源。

在 `animatic_review_receipt` 引用最终带声样片回执。样片镜头使用正式镜头 ID，按冻结声样本区间截取同一批封存帧，在 `observations` 记录实际可见的内容和变化。修改图形、模型或镜头后重新核对相关片段。合成入口核对基线、冻结声、样片、源文件身份、选中镜头的帧区间和封存像素身份。只有题材不需要空间表达且用户没有要求三维时，使用 `visual_refinement.three_d_omission_reason`。其他题材可以显式启用同一校验。

样片编码报告绑定实际消费的镜头清单和封存回执。早期报告缺少这两项时，重新编码带声样片以登记身份。程序检查文件身份和时序。制作侧检查二维与三维各自承担的作用、实际画面和视觉改善，用户确认按对应版本登记。

统一入口负责选择基线。迁移旧工程时移除项目内的 `baseline_id`、`baseline_version` 和 `production_binding`，改用当前项目的镜头清单和有声样片回执。

## 历史项目

旧 v1 构图与 v2 对象舞台保留原工程和回执，用于研发比较、回归与显式复现。参照[可执行视觉契约](executable-visuals.md)、[对象舞台](object-stage-v2.md)和[Editorial](remotion-editorial.md)。复现归档的旧模板日更时另建内部目录，使用 `render.py --backend-only --legacy-reproduction --visual-engine remotion_editorial`。研究旧项目得到的改进，通过 main 的候选和升级入口进入日更。
