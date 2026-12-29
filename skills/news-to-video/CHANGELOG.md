## 2026-12-29 · AIDC 日更横竖双标题封面

北京节目日期 2026-12-30 起，常规 AIDC 双地域新片在正式合成后独立生成横竖两张封面，国内、海外各用一条短标题。保留片内首帧和发布标题，历史封面回执继续只读。用例 157–158。

## 2026-12-21 · 新配音句间衔接

自北京时间 2026-12-22 起，新一期 B 声按实际起音与收音整理句间停顿，平滑衰减弱声。保留历史候选和冻结原声。 用例 151–153。

## 2026-12-10 · B 声连续性与 IDC 机制镜头

- 新配音先形成可试听的干声与 cue，附实际原速试听记录后才能冻结。局部连读沿用固定 B 声，文字和时间实测后进入同一主时间线。
- IDC 关键机制在首次粗动态复核中检查对象、触发、变化和结果。正式新作记录素材使用依据与三个封存帧，对资料只支持静态呈现的情况记录边界。用例 135–137 覆盖新配音、素材导演和任务范围。

## 2026-12-09 · IDC daily portrait-cover scope retired

## 2026-12-08 · 日更合成启用 motion-showreel

- `2026.12.08-1` 通过正式升级入口启用。日更消费封存画面、投影和字幕。Remotion 作为历史复现及回退入口。用例 134 覆盖后端选择和冻结声保护。

## 2026-12-08 · 设备动作精修标准

- 日更设备与工程状态镜头按对象连续性、可见状态变化、供电或流向以及结果停留安排精修。声音提示为口播留空间，按相邻有效人声校准并原速试听。编码后检查 326px 画面和带声原速播放。
- 用例 133 覆盖制作指导与合成后端启用的边界。正式合成后端按生效基线选择。

The local IDC daily portrait-cover extension was retired before public export. The public episode verifier checks the recorded image and receipt identities in historical episode files. The supported delivery kinds are text, script, and video.

## 2026-12-01 · EXP-14 日更编辑接入

- 从具体处境进入，沿资料补全关系与机制。规模数字服务解释，可能解释保留归属及查证线索。
- 制作侧首审、修订后，聚焦提交需要用户判断的问题。真实材料试稿 v2 已获用户通过并完成节目身份校验。用例 130–131 覆盖新稿、送审和确认稿保护。

## 2026-11-30 · 日更 IDC 栏目衔接

- 独立配乐支持原曲取段及两侧独立的半余弦淡变，混音回执记录实际样本和曲线。
- 在锁稿、带声预演和编码回看分别核对片头进正文、正文进尾幕。关键字幕先指出画面中要看的对象与变化。

## 2026-11-28 · 路线覆盖与同画面验证

- 混合分镜检查覆盖 PNG 的透明区、对应 Blender 底图 RGB、字幕保护区及预期变化窗口。
- 路线数据和设施状态按证据归属，标注锚点取实际机位投影。用冻结原声词点安排动作和显示字幕，以同一母版复核编码后的带声与静音短段。

## 2026-11-21 — 精炼成果与真实消费者

- 用户认可21秒样片方向并明确不制作整片；固化诊断、素材内容角色、语义字幕、冻结原声与分层验收方法，保持题材适配。
- 兼容nodes/source/summary，记录来源与摘要优先级差异，冲突节点、空对照、空检查板和空shot覆盖在生产前拒绝。
- 检查板保留全部条目；两项对照使用中性或作者明确标签，不默认声称前后变化。
- 新增只读原声审查窗口提取器及身份回执；本次资源参数支持单任务、顺序编码和有界线程，无共享运行时改写。
- 146项本机回归通过，含实际TSX显示组件检查；公开声音适配、独立新机、声音设备试听与样片一般认可各自保留证据范围。
- 技能触发、experimental/on-demand及非core定位不变；未制作新视频、TTS或生图。

## 2026-11-11 — 唯一Remotion Editorial方案

用户明确要求删除其他方案。移除退休渲染器及其布局/人物层/镜头脚本、说明和入口，默认无参数调用即为Editorial；旧布局配置在音频前停止，须另存迁移副本。保留生图、唯一B声、音乐、SVG准备与一期一片规则。以下历史记录仅描述当时状态，不再代表当前可用方案。

## 2026-11-11 — Editorial 底部字幕轨

Remotion Editorial 默认保留 y=904..1080 的固定底部字幕区域，素材和镜头内容在其上方自由布局；字幕按实测语义时间线替换，仍可显式关闭并独立交付 SRT。
## 2026-11-11 — Remotion Editorial 画面模式

新增完全独立于旧版式的文稿驱动横屏画面引擎。Remotion 只渲染代码生成的编辑式镜头和可选本地图片，现有 B 声、音乐、生图、SRT、语义时间线和 FFmpeg 合成继续复用。支持 hero、flow、chart 三种镜头；旧 Pillow 与 HyperFrames 项目不迁移，默认行为不变。

## 2026-11-11 — 可选 HyperFrames 画面

接入本地网页画面引擎，共用原有生图素材、B 声、音乐、语义时间线和 FFmpeg 合成。支持图像缓推、按语义片段点亮原创 SVG、数据条展开。默认保留 Pillow；用 MoE/SSD 三幕对照样片验证画面和音轨。技能触发和生命周期无变化。

## 2026-11-04 — Windows B-backend load compatibility

Full-project execution exposed a native access violation in direct CUDA safetensors storage slicing. Load the same pinned weights on CPU, then move both the main model and speech tokenizer to CUDA and update their wrapper devices. Reference, generation parameters and the sole B voice remain unchanged. Bound long-script generation to eight clips per isolated process, release per-clip allocations and resume completed caches after failures; added a behavioral regression for batching and reuse. Reused the DORA visual assets for a complete new narration/timeline render and included the used free music plus publication attribution in the project delivery.

## 2026-11-04 — Sole approved B voice and zero-budget music

User selected the separated-reference B male voice as the only enabled default and retired previous narration. Replaced the Kokoro execution/setup/check paths with a separate, pinned local Qwen backend, private reference hash policy, isolated cache identity and explicit old-project migration. Added five official Kevin MacLeod CC BY 4.0 tracks, provenance/checksums, stereo voice-first mixing and publishable attribution. Missing voice/reference/weights/music license fails without fallback. Synchronized templates, runtime docs, routing default and regression specifications; experimental/on-demand scope unchanged.

## 2026-11-02 — Existing-script execution

Added an existing-script entry and references/script-handoff.md: preserve narration and scene order, map scene/segment/asset/source identities, merge negative instructions into the actual generation prompt, generate each unique asset once and bind reuse paths, respect script visual choices with scoring override reasons, and audit measured timing and script consistency. Added agent-authored script-map.json and script-execution-report.md handoffs; neither is claimed as automatic renderer output. Documented missing-image fallback as an incomplete script execution. No renderer/API protocol changes; existing creation and music-only workflows retained. Routing and regression cases updated; lifecycle remains experimental/on-demand.

## 2026-10-31 — Visual choice accountability

Added editorial scoring reference and offline auditor; versioned new projects run preflight before generation/voice. Compare image and non-image alternatives; support image+diagram; facts/source/layout/execution gates outrank score. Existing music-only projects remain compatible. Added four prompt regressions and eight executable tests. 34 local tests pass; no audience efficacy claim.
## 2026-11-03 — Local image connection discovery

Recorded the verified external image-demo connection/credentials paths in generated-images.md and linked the lookup step from SKILL.md. Check existing paths before asking the user again; keep secrets outside skill and deliverables. Narrow user-requested documentation correction; no trigger, routing, lifecycle or renderer change. Validation: local configuration files located; image API execution tracked separately in the current production report.

## 2026-11-04 — B narration playback at 1.25

User requested +0.25 from native 1.0. Default playback is now 1.25 through pitch-preserving FFmpeg atempo; native B synthesis caches, reference, model and sampling remain unchanged. Tempo caches isolate source bytes and speed, and captions use processed clip lengths. Music stays at original speed. Explicit 1.0 reproduces native playback. Updated renderer, migration, examples, routing and behavioral tests; skill scope and lifecycle unchanged.


## 2026-11-04 — Default B playback revised to 1.15

User revised the default to 1.15 and explicitly excluded changes to the existing video. Updated the sole-B default, example, routing and regression expectations; export a dry audition only. Existing project, MP4, captions and ZIP stay unchanged.

## 2026-11-04 — Approved audible music bed

User accepted the audition: default music relative -16dB, extra duck 2dB; detect actual PCM activity at 20ms/-36dBFS with existing hold/smoothing. Explicit project levels remain respected. Synchronized examples/docs/evals and tested release during silence. Noise cleanup is an audition-only candidate, not an approved B voice processing default. Existing video/archive remain unchanged.

## 2026-11-04 — Skill-local image API configuration

User requested removing the image-generation dependency on the temporary Codex image-demo directory. Copied the verified Images API connection and separate local credential into `config/image-generation/`; updated canonical discovery and CLI examples. The old directory is historical only. Credentials remain excluded from generated assets, reports, delivered projects and shared skill archives. No API, rendering, voice or lifecycle behavior change.

## 2026-11-05 — Approved mild B denoise enabled

User adopted the audition. Enable fixed afftdn nr8/nf-35/tn0/gs6 after tempo, with 600-sample delay compensation, exact length, active-RMS matching and peak guard. Preserve raw synthesis/reference identity, isolate cleanup caches and report actual cleanup in validation. Sole B default1.15 and approved music -16/2 remain. Existing deliverables are not regenerated.


## 2026-11-12

- Added Editorial `story` scenes with 2–4 semantic shots and relative timing.
- Added consumed `motion_plan` presets for entrance, node stagger and camera push.
- Added `visual_strategy`, `motion-report.json`, and story shot validation.
- Kept Remotion Editorial as the only final renderer; SVG and generated images remain separate evidence/scene asset paths.

## 2026-11-12 · 通用日更导演契约

- 用户确认单一横屏模式；固定底部字幕和B声系统，其他区域按主题创意，不再以AIDC或固定顶部/卡片布局约束所有视频。
- 增加视觉导演参考、故事世界与逐幕理解目标、长期资产候选清单及人工连续性审查。
- 新制作使用director_contract_version=1；故事规划预检与报告接入生图/渲染，旧项目标为未评估。
- 付费新图上限改为10；同一生成目录持久记录尝试次数，缓存不计，失败/未确认计入；其他本地制作能力不设成本配额。
- 同目录重做画面时检查口播/声音/时长身份；保留固定声音、既有配音缓存与字幕主时间轴。
- 不宣称新增任意外部音频导入、自动资产数据库、所有动效预设或图片连续性自动识别；生产质量仍需真实出图/渲染验收。
