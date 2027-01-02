# 当前交接

[开场试验](progress/2027-01-02-opening-trial.md)仅在明确启动后按发布记录分轮。下一步用现版积累单条基线。

北京时间 2026-12-30 起，按[双标题封面流程](../skills/news-to-video/references/daily-editorial-workflow.md#aidc-日更双标题封面)在常规 AIDC 日更正式合成后核验横竖版。首期用真实回执检查短标题、裁切和时长遮挡，随片交付两张 PNG。

北京时间 2026-12-26 起，常规双地域数据中心日更经节目清单渲染[深色双行首帧](../skills/news-to-video/references/daily-editorial-workflow.md#横屏首帧标题区)，首期按带声预演与正式 MP4 检查首句字幕承接。

北京时间 2026-12-26 起，常规数据中心日更先按[国内外选题规则](../skills/news-to-video/references/daily-editorial-workflow.md#idcaidc-常规日更地域覆盖)采编和锁稿。首次真实双地域节目制作及发布后的观众表现待观察。

新配音按[句间衔接规则](progress/2026-12-21-voice-joins.md)核对跨日恢复，使用生成命令返回的试听路径。下一期原速检查句尾、擦音和慢起音。

新稿按[编剧首审与分镜连续性](progress/2026-12-21-editorial-beats.md)准备关键幕。下一期观察删改后有无遗留标注及误导画面。

关键幕送审默认使用[审片器模板](../skills/news-to-video/assets/key-scene-review.html)。使用当期真实粗动态替换合成示意，复验播放状态、进度与分幕跳转。

日更基线 `2026.12.08-1` 已启用 motion-showreel。真实非 IDC 节目的整期复验仍待有效母版。[迁移记录](progress/2026-12-08-motion-showreel-candidate.md)

设备动作精修标准已接入日更。合成引擎迁移沿用独立候选、完整节目复验和启用流程。 [本批记录](progress/2026-12-08-equipment-motion-craft.md)

更新：2026-11-21（Asia/Shanghai）。先读AGENTS和ROADMAP；任务状态仅在ROADMAP维护。

## 当前焦点

为授权 B 声设置 0.6B 模型见[运行配置](../skills/news-to-video/references/local-runtime.md)；采用新闻内首尾的项目使用[横屏首帧标题区](../skills/news-to-video/references/daily-editorial-workflow.md#横屏首帧标题区)。带声真机和编码首帧按[验证范围](progress/2026-12-19-compact-voice-opening-title.md)分别记录。

运行目录迁移的可移植操作见 [运行与存储验证](progress/2026-12-19-portable-runtime.md)。继续使用现有配置优先级和 main 样例复现。

下期 IDC 在分镜先定每镜的信息任务、证据、素材作用和承接。编码后在正式 MP4 上逐镜核对实际用到的素材、动作与口播字幕及镜头承接，按显示时间点记录缺口。B 版新配音先试听候选，再冻结同一份干声和 cue。听到句间换声时，可按同幕连续字幕生成同一 B 版的连读候选，核对字词与实测时间后再复听。[EXP-21 实施与验证范围](progress/2026-12-10-voice-continuity-and-demonstrations.md)

本机资产层调音台常备，首尾音乐、正文人声和正文背景音乐的默认值均为 +32 dB。下一期 IDC 在正式混音后核对固定入口切换与两处交接。[EXP-16 实施核验](progress/2026-12-03-mixer-asset.md)

IDC 日常制作继承 2026.12.03-1，从固定资产策略读入 9 秒片头和 7 秒尾幕。公开安装用 runtime 的 `idc_bookend_picture_policy` 指向已授权策略。新作继续按北京时间建目录并走分阶段空间预检。[EXP-17 启用与核验](progress/2026-12-04-idc-fixed-column.md)

下一期 IDC 日更新稿按[日更编辑工作流](../skills/news-to-video/references/daily-editorial-workflow.md#制作侧首审与送审)从具体处境切入，制作侧先审并修订，再提炼需要用户判断的事项。EXP-14 首份真实试稿的文字验收见[本批记录](progress/2026-12-01-exp14-daily-editorial.md)。

12 月 1 日起，IDC 日更在锁稿、带声预演和编码回看核对两处栏目切点。字幕先引导看哪个对象，再随画面讲清变化。配乐使用独立取段和半余弦淡变。[制作核验](progress/2026-11-30-idc-bookend-continuity.md)

EXP-11 的新配音只使用 B 版。公开 CI 使用静音两镜测试画面、字幕及完整解码。历史叔傅包的 B 版试听验收失败，本机 B 版替换样片已获用户试听确认。[同步记录](progress/2026-11-30-main-reproduction.md) · [运行步骤](../examples/main-reproduction/README.md)

PROD-01 已由会话 `01a1f934-d7a6-7220-961c-5ab5fcae26d1` 实际制作并交付新一期《十八面镜子，一束星光》，主题为韦布望远镜2022年分段镜校准，采用“现象—误判—相位—全仪器边界”结构。完整命令、来源、设计、预演、整片、返修与限制见[本期进度](progress/2026-11-20-prod-01-webb.md)。没有用旧IDC／cavern片或REP-09阶段认可替代本片验收。

本地权威作业根：`<MEDIA_WORK_ROOT>/jobs/2026-11-20/prod-01-webb/`。

- 完整成片：`output/video.mp4`，59.833333秒／1436帧，1920×1080／24fps；SHA256 `d139cc71fc834b8e2c47712f867ef8f4af97f83305fb42fe14639d9018f3c3c9`。
- 字幕与声音：`output/captions.srt`、`audio/voice.wav`、`output/mix.wav`；10条连续实测语义cue，公开qwen-uncle-fu-v1冻结干声，无私人参考、音乐或模拟现场声。最终合成不再TTS／变速／降噪／重拼。
- 可编辑交付：`prod-01-webb-editable.zip`，63文件／14,044,602字节，SHA256 `39355d170206fb8d1728a72ea82a6afe1d2bed6697f9ebda5153ec0c7b3de470`。包含两个真实blend、原创字卡／作者脚本、来源／许可、事件／镜头／音频身份、主片与预演。包内逐文件SHA已核对，不含runtime、权重、字体、Key、网页影像或私人声音；完整PNG及原始HTML留job。
- 证据：`quality-review.json`、`technical-review.json`、`artifact-manifest.json`、`phase-repair-provenance.json`、`source-dependency-review.json`；原母版及失败／恢复日志保留。NASA三份一手页面URL、HTML及哈希在sources；本片只用原创示意，不冒充实测光路、整星复原或2026新闻。

## 必须保留的验收边界

实际完成：正式render.py与独立verify.py完整解码、1436帧及10条字幕连续、输出干声字节保持、双声道PCM等于单声道干声复制、峰值0.779968、123项公开回归；Chrome从头1.0／unmuted播放至59.833333、关键状态与相位段定点复核。15张编码后抽帧另用于排版，不称持续观看。

尚无本片持续人眼观看、人耳读音／耳机／普通扬声器试听、手机实机或用户认可证据；不能从ended、未静音或抽帧外推。390px竖屏内嵌字幕偏小，不判通过；844px桌面横放模拟字形可辨，仍不是手机实机。建议实际手机全屏横放并核对SRT／声音；收到设备、时间点及听感反馈后，在当前job返修对应层，再收口唯一任务表。没有新机或远程发布证据。

相位段曾因顶点线性混合在中态缩小波幅，已改为定幅波列平移，仅重渲156帧。其余1280帧先与原1436帧回执逐项SHA匹配，再按原源／参数技术重新登记；两个源和原回执保留，不将原帧伪称新源生成。恢复采用shots.json三段清单，不能只打开旧源的失败相位段判定正式片。

## 前序与后续边界

PUB-07沿用[发布收尾](progress/2026-11-20-open-source-publication.md)：发布载荷 `dc412bf087e1f67a5da32addb553a09495f4b5d2`、收口 `6be44db792ae8c9d7e190f7ffb714979b6b07fdc2`，当时origin/main与GitHub入口已核验。本轮没有重新提交／推送、改远程历史或新增发布。

REP-09用户阶段验收与旧负反馈均保留，见[阶段记录](progress/2026-11-20-joint-directing-v3.md)；旧根为 `<MEDIA_WORK_ROOT>/jobs/2026-11-20/joint-directing-v3/`。旧C junction不变，新作业／暂存在E盘。前序阶段认可不扩展到本片或跨设备声音。

OPS-01 已由会话 `01a1f934-d7a6-7220-961c-5ab5fcae26d1` 实际推进并进入待验证：`ops/` 预检、缓存审计、回执恢复演练、相对源包、公开最小示例、同机 clean venv 和无GPU CI入口已落地并实跑。详细命令和回执见[OPS-01进度](progress/2026-11-21-ops-01.md)。REP-02／REP-02-01第二台Windows/NVIDIA机器、REP-03完整真实Web3示例、REP-04远程CI回执与远程发布仍按各自证据单独记录，不能由本机结果外推。

当前可复核产物：PROD-01 `ops-preflight-final.json` 为 pass；`ops-cache-audit.json` 扫描5288文件并登记1681组重复SHA；`ops-recovery-drill.json` 的 baseline／拒绝／恢复均通过；可搬迁源包位于 `<MEDIA_WORK_ROOT>/jobs/2026-11-21/ops-01/prod-01-webb-source.zip`，46项、SHA256 `84861087318c2f6c78469f538f90151e92a268166d9638fb785fc357e652345d`；同机clean venv记录在 `clean-env-reproduction.json`。这些文件都在E盘作业区，不进入Git。

三个媒体技能本体本轮零修改，未触发维护同步；PUB-07答复没有作为永久授权。未来首次技能写入前仍按media-maintenance询问本批同步选择。私人声音、Key、runtime、模型、客户资料及未授权素材继续不进Git。

本任务本地审片服务已停止，18766无监听，无制作子进程残留。job/tmp、__pycache__及自动blend1备份的清理被自动审批拒绝（仅返回blocked by policy），故保留；未换方式删除，不影响正式视频或工程包。


## 精炼成果固化接续（2026-11-21）

用户明确不继续制作整片，要求落实其余精炼成果并同步推送远端。EXP-05落实字段映射、空内容防护、全部检查项真实显示、独立对照标签、冻结原声审查窗口及项目级资源参数；canonical146/public151项回归通过。技能入口为[精炼与复用](../skills/news-to-video/references/refinement-workflow.md)，证据见[本批progress](progress/2026-11-21-refinement-consolidation.md)。

本次不包含新媒体、有声样片、私人声音、源PDF或新机／设备试听证明。用户一般赞许只认可对应短段方向，技术、连续观看、人耳及用户反馈分开；未来不得把本轮授权解释为继续整片制作。其他PROD-01／OPS-01工作和已有未提交改动继续保留；本条不改变它们的原验收状态。

## 对象状态叙事接续（2026-11-25）

已将独立新闻场景、对象前后态、最终口播短段、实际画面和声音消费者接入 [news-to-video](../skills/news-to-video/SKILL.md)。公开复验入口见[合成示例](../skills/news-to-video/assets/object-state-preview/README.md)，当期证据见[本次进度](progress/2026-11-25-object-state-narrative.md)。下一轮研究先复核当前范围，再以具体验证方法对比可选价值目标及同方向产品。

## 稳定日更门槛接续（2026-11-26）

稳定日更门槛已接入本机 `news-to-video` 的 `stability_gate_version: 1` 入口和回执校验。历史 `legacy`、旧 `daily-v1`、简单图解与独立 Blender narrative 继续兼容。今日 IDC 独立复做目录为 `<MEDIA_WORK_ROOT>/jobs/2026-11-26/idc-20261126-stability-gate/`，新版视频、字幕、预演回执、整期复核、验证报告和稳定门槛清单已绑定新的哈希。稳定结论是 `deferred`，技术解码、实际画面和连续声画通过，持续人工观看、人工试听、手机、耳机、普通扬声器、观众复述、跨机复现和本片用户认可没有证据，不能登记稳定日更通过。

Blackbird 同画面对照在整期复渲后补齐。下次涉及主体动作、路径或状态变化时，把静音去口播字幕版和同画面冻结口播版前置到整期合成之前。具体文件与跨期验证范围见[验收记录](progress/2026-11-26-idc-daily-acceptance.md#2026-11-26--稳定日更门槛与独立作业复做)。

维护者已指定 `Westgate-Traffic-Silent.mp4` 为最新视觉成果标准。旧 IDC 信息卡版保留为历史交付，当前三维返修作业根为 `<MEDIA_WORK_ROOT>/jobs/2026-11-26/idc-westgate-standard/`。先查看整期静音版的主体、方位、触发、动作与结果，再核查同一画面流的冻结原声版。文件身份、抽帧观察和剩余验收范围见[返修记录](progress/2026-11-26-idc-daily-acceptance.md#westgate-视觉基准与-idc-返修)。

## Daily Media Lab 下一阶段日更入口（2026-11-27）

日更编辑计划已接入 `news-to-video`。下一期先用
`skills/news-to-video/scripts/daily_editorial.py validate-plan` 检查观众问题、
观众收获、切入点、表达方式、交付标题、可选互动和价值意图，再用
`episode.py init --editorial-plan` 绑定计划文件。当前演练使用真实卡亚尼证据包，
但没有把演练清单当作交付或采用。

- 计划契约：[日更编辑工作流](../skills/news-to-video/references/daily-editorial-workflow.md)
- 结构入口：`skills/news-to-video/scripts/daily_editorial.py`
- 11 月 28 日演练证据：见当期实施核验
- 当前公开里程碑：[实施核验](progress/2026-11-27-daily-editorial-next-phase.md)

方向建议进入独立方向板，由人工记录 `accepted`、`revise_after_evidence` 或
`parked` 的理由。私人抖音导出和评论只有在用户明确发起“复盘”后读取。正式发布仍由维护者控制。

## EXP-08 · 统一制作基线

新一期通过 `production.py new` 自动读取已启用的 2026.11.28-1。已有节目通过 `production.py revalidate` 使用原期编辑计划和证据，在新路径生成复验版。公开配音沿用已授权的叔傅音色。验证和独立机器复现情况见[本批记录](progress/2026-11-28-unified-production-baseline.md)。

## EXP-09 · 混合分镜透明覆盖

新增覆盖 PNG、原始底图像素和动作窗口核验。公开混合分镜示例从同一封存母版生成带声与仅画面两版，路线证据、词点与复验入口见[本批核验](progress/2026-11-28-mixed-shot-transparency.md)。

## EXP-10 · 关键幕集中审片

新一期在精修前交一个按成片顺序的视觉审片板块。板块含关键幕连播、稳定幕号、标注构图和可静音播放的粗动态。用户确认当前版本后，视觉精修与配音并行。技能用冻结后的实测 cue 对齐并自验声画。参照[关键幕集中审片](../skills/news-to-video/references/editorial-handoff.md#关键幕集中审片)和[本批核验](progress/2026-11-28-key-scene-review.md)。


## IDC 栏目包装升级与 RD120 续验（2026-12-01）

制作基线 2026.12.01-1 已在本机和 GitHub main 启用，12 月 1 日受管作业已走完六幕静音集中审片及正式交付。后续新作由 `production.py new` 继承生效基线。RD120 B r2 短段已获认可，遇到适配素材并实际采用时登记镜头、成片、证据、时间码及投入。观众复述和设备试听待采集。[本批证据](progress/2026-12-01-idc-bookend-upgrade.md)

## 2026-12-09 · IDC 日更封面范围退役

IDC 日更新作交付横屏视频和字幕，沿用现有图片输入与栏目首尾。历史节目清单里的封面产物和随附回执可以用 `episode.py verify` 核对文件身份。[范围记录](progress/2026-12-09-idc-cover-retirement.md)
