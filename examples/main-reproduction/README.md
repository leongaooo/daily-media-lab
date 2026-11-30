# 复现 main 的两镜样例

两句已公开的叔傅合成干声驱动两个合成镜头。每镜同时包含 Blender 实际渲染的三维背景和原创 SVG 状态图。样例代码与图形采用仓库 MIT 许可。冻结 WAV 的来源与许可见[公开声音样例](../public-voice-smoke/README.md)和[第三方许可](../../THIRD_PARTY_NOTICES.md)。Noto 字体遵照 [SIL OFL](https://github.com/notofonts/noto-cjk/blob/Sans2.004/Sans/LICENSE)。

脚本默认用 `b-male-v1` 实际合成两句中性文案，按实测 cue 重建同一套 Blender 与 SVG 镜头。默认调用需要 `--runtime` 指向经授权的 B 版运行配置。公开 Windows CI 显式传入 `--voice qwen-uncle-fu-v1`，使用已公开的叔傅干声，Artifact 名称以 `uncle-fu-public-fixture-` 开头。验收视频的声音时，读取 `production-receipt.json` 的 `selected_voice` 或 `reproduction.json` 的 `fixture_voice`。

## 支持矩阵

| 路径 | 环境 | 回归证据 |
| --- | --- | --- |
| 固定干声合成 | Windows x64、Python 3.13、Node 22、Remotion 4.0.542、Blender 4.4.3 Cycles CPU、Google Chrome、FFprobe、固定 Noto Sans CJK SC | [Windows CI](../../.github/workflows/main-media-reproduction.yml)在每次推送 main 和 PR 实际从安装运行到 MP4。实际支持以对应提交的成功回执为准。 |
| 默认 B 版新配音 | Windows x64、独立 Qwen 环境、NVIDIA CUDA 12.6、固定 1.7B Base 模型、授权原版 B 参考、速度 1.15 | 维护者本机实测新合成。公开 CI 核对默认选择。配置见[声音安装指引](../../skills/news-to-video/references/public-voice.md)。 |
| 显式选择叔傅新配音 | Windows x64、独立 Qwen 环境、NVIDIA CUDA 12.6、固定 CustomVoice 模型、速度 1.15 | 维护者本机实际合成。公开固定干声 CI 复验合成链路，使用既有 WAV。配置见[声音安装指引](../../skills/news-to-video/references/public-voice.md)。 |
| 制作契约 | Ubuntu CI、Python 3.13 | [Python tests](../../.github/workflows/python-tests.yml)验证编排、媒体身份、字幕、失败路径和 OPS 工具。 |
| 其他 OS、字体、GPU、驱动与私人声音 | 各自核验 | 保持各设备的证据。跨环境时画素、字形、TTS 样本时长及 MP4 编码可能不同。 |

## 从干净检出运行

安装 Git、Python 3.13、Node.js 22、Google Chrome、FFprobe 和 [Blender 4.4.3](https://download.blender.org/release/Blender4.4/)。从 [Noto Sans CJK SC 2.004](https://github.com/notofonts/noto-cjk/tree/Sans2.004/Sans/OTF/SimplifiedChinese) 取 Regular OTF，SHA-256 为 `2c76254f6fc379fddfce0a7e84fb5385bb135d3e399294f6eeb6680d0365b74b`。使用 PowerShell 并按本机安装位置调整变量，工作卷留至少 2 GiB。

```powershell
git clone https://github.com/leongaooo/daily-media-lab.git
Set-Location daily-media-lab
$work = '<现有可写目录的绝对路径>'
$blender = '<Blender 4.4.3 可执行文件>'
$font = '<NotoSansCJKsc-Regular.otf 的绝对路径>'
$chrome = 'C:/Program Files/Google/Chrome/Application/chrome.exe'
$ffprobe = (Get-Command ffprobe.exe).Source

python -m venv "$work/render-env"
$py = "$work/render-env/Scripts/python.exe"
& $py -m pip install -r skills/news-to-video/assets/requirements.txt playwright==1.58.0
npm.cmd install --prefix "$work/remotion" --no-audit --no-fund '@remotion/cli@4.0.542' 'remotion@4.0.542' 'react@19.3.1' 'react-dom@19.3.1'

& $py examples/main-reproduction/run.py --job "$work/main-reproduction" `
  --blender $blender --font $font --ffprobe $ffprobe `
  --remotion "$work/remotion" --browser $chrome --voice qwen-uncle-fu-v1
```

验证默认 B 版时，将最后的 `--voice qwen-uncle-fu-v1` 换成 `--runtime $bRuntime`，其中 `$bRuntime` 指向已配置的 B 版 runtime JSON。使用新作业目录，核对 `selected_voice` 为 `b-male-v1`，再播放该目录的 `delivery/video.mp4`。

每步成功后继续。失败时阅读对应错误，使用新的空作业目录重跑。脚本依次建立锁稿、渲染并封存母版、生成带声样片、在 Chrome 上原速播放并检查编码抽帧，再调用 `production.py new` 读取当前生效基线。输出包括 `delivery/video.mp4`、`delivery/captions.srt`、两镜前中后六张抽帧、制作回执与 `reproduction.json`。

固定样例的契约为 1920×1080、24 fps、237 帧、两条 SRT、完整解码、冻结干声逐字节一致。检查 y904 以上不同区域的 2D 和 3D 编码像素相对各自封存母版的 RGB 均值误差，并抽测 y904–1080 内的字幕像素。运行报告关联提交、工具版本、字体、实际范围、MP4 和回执身份。正式节目的人眼观看、耳机／扬声器试听、手机实机与用户认可另行记录。
