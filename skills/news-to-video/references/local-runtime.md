# Portable media runtime

## 作业根与暂存

将 `NEWS_TO_VIDEO_MEDIA_ROOT` 设为你选择的独立媒体根绝对路径，即可启用自动清理。 作业位于 `<media-root>/jobs/YYYY-MM-DD/<episode-id>/`，日期按北京时间。作业内使用 `source/`、`audio/`、`frames/`、`output/` 和 `tmp/`。可再生跨作业缓存采用 `cache/YYYY-MM-DD/<owner>/`，长期价值资产放在既定的 `assets/` 或素材库并登记用途、来源、许可及依赖。浏览器复用已安装的 Chrome、Edge 或 Headless Shell。

### 独立维护目录与跨卷切换

将运行配置、独立 Python 环境、固定渲染依赖、模型、私有参考和受管媒体集中到自己选择的维护目录。用 `NEWS_TO_VIDEO_RUNTIME`（或单次运行的 `--runtime`）指定运行配置，用 `NEWS_TO_VIDEO_MEDIA_ROOT` 指定其中的媒体根。显式配置优先。保留系统 Python、Node、浏览器、字体和显卡驱动等公共安装，并核对配置解析后的真实路径。

跨卷时先停止相关写入，按归属复制专用目录。Windows 虚拟环境在目标卷重新建立，调用目标解释器安装固定依赖或重建已复制依赖的命令入口。核验解释器前缀、命令启动器和底层解释器路径。复制素材与受保护回执时核对字节数、SHA-256 和引用，只重绑能验证为同一内容的路径。历史记录保留原字节及迁移映射，确认需要长期留存的旧证据放在自动清理范围外。

切换后先复查锁稿、配置、活动基线、媒体根、清理范围及一次实际编码。只在核验后退役明确授权的源目录。系统分页文件独立管理。运行配置、模型、私人声音和作业留在仓库外。

### 目录和清理时点

创建新节目时先执行 `python scripts/production.py start --job <dated-job>`。正式新作或 Blender 先于该命令启动时，入口同样检查跨日清理。按北京时间生成预览和执行回执，放在媒体根的 `governance/storage-receipts/`。范围为更早日期的受管作业和缓存，包括已发布的本地成片及其工程。当天及未来日期、未归属目录、链接、活动锁和价值资产受保护。暂缓项可在写入结束后重跑开工入口复查。

仍被引用的旧输入应在开工前登记到 `governance/active-media-inputs.json`，每条写相对媒体根的 `path`、`action: retain` 及 `reason`。必要文件迁入当前作业后，核对哈希、实际引用和恢复入口，再解除保护。登记文件路径会保护包含它的作业。只在需要时迁移所用文件。

### 保留与回收

交付核验后，合成入口按封存母版验证并回收可重建的独立画面暂存。即时盘点其余已无引用的可重建缓存和样片，记录实际删除、暂缓原因、卷余量和恢复入口。检查合成暂存时使用 `media_storage.py --job <dated-job> --stage-output <output> --project <project.json> --receipt <preview.json> --reason <reason>`，预览后指定新的回执路径及 `--apply`。需要 Remotion Studio 暂存时使用 `--keep-narrative-stage`。

需要对特殊旧作业显式审核时，仍可使用 `cross_day_storage.py --root <media-root> --as-of YYYY-MM-DD --review <review.json> --receipt <preview.json>`。执行时另用一份回执并加 `--apply`。手动清单的 `path`、`action`、`reason` 与自动流程共用路径、活动输入和作业锁检查。

### 渲染和运行时

See [installation](../../../docs/GETTING_STARTED.md) for the explicit public voice and render-only routes. Daily composition selects motion-showreel from the [active baseline](production-baseline.md#motion-showreel-日更合成). Set the browser, renderer, dependencies, FFmpeg, FFprobe and readable Chinese font in a local runtime JSON. Frozen narration can be composed independently of Qwen. Historical Remotion projects use the original runtime and explicit reproduction command.

Blender 4.4.3 was tested locally with EEVEE on an RTX 3060 Ti. Use scripts/blender_render.py shots.json --blender <installed executable>; the executable path is configured by the caller. GPU and fresh installation on another machine remain unverified. Source, engine and worker identities must match; do not silently switch renderer.

New synthesis uses the B voice with an authorized reference. Set up 0.6B Base for reusable local voice conditioning or retain an existing pinned 1.7B Base profile. See [B voice setup](public-voice.md). A frozen final vocal uses its original mono audio, hashes and measured cues. Keep reference audio, keys, weights, runtime files and private samples outside the repository.

## 作业空间治理

对配置媒体根内的作业，Blender、正式配音、合成和编码阶段必须收到本阶段的 `--min-free-bytes`。预算为该阶段在实际卷上将新增的母版、合成副本、编码输出与 `tmp/` 临时数据的共存峰值，再加预留。预检在启动该阶段写入前执行。卷用于本期时，运行环境的 `TEMP/TMP/TMPDIR` 指向作业内 `tmp/`，阶段结束恢复进程设置。显式预算同样适用于其他符合日期目录结构的作业。

示例中的数值仅用于展示命令，按当期估算填写。

```powershell
python scripts/blender_render.py <shots.json> --blender <blender> --min-free-bytes 4294967296
python scripts/production.py new --episode <episode.json> --project <project.json> --output <output> --min-free-bytes 2147483648
```

实际余量不足时，符合当日条件的作业先复查可清理项并再次测量。仍不足时阶段退出，防止继续写入大文件。`storage-preflight-*.json` 记录阶段、临时路径、预算及实测余量。渲染阶段共用作业锁。中断遗留锁需核实原进程和所有写入子进程已退出后才能恢复。
