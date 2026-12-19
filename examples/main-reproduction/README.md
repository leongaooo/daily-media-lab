# 复现 main 的两镜样例

每镜包含 Blender 渲染的三维背景和原创 SVG 状态图。样例代码与图形采用仓库 MIT 许可。Noto 字体遵照 [SIL OFL](https://github.com/notofonts/noto-cjk/blob/Sans2.004/Sans/LICENSE)。

带声测试使用 `--runtime` 和授权 B 版参考，按实际合成的 cue 排帧。公开 Windows CI 使用 `--silent` 和固定的测试时间线，产物名称以 `silent-caption-fixture-` 开头，保留烧录字幕和 SRT。

## 支持矩阵

| 路径 | 环境 | 回归证据 |
| --- | --- | --- |
| 静音画面与字幕 | Windows x64、Python 3.13、Node 22、Remotion 4.0.542、Blender 4.4.3 Cycles CPU、Google Chrome、FFprobe、固定 Noto Sans CJK SC | [Windows CI](../../.github/workflows/main-media-reproduction.yml)在每次推送 main 和 PR 实际从安装运行到 MP4，并解码检查音轨为静音。 |
| 默认 B 版新配音 | Windows x64、独立 Qwen 环境、NVIDIA CUDA 12.6、固定 0.6B 或 1.7B Base 模型、授权原版 B 参考、速度 1.15 | 维护者本机实测新合成。公开 CI 核对默认选择。配置见[声音安装指引](../../skills/news-to-video/references/public-voice.md)。 |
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
  --remotion "$work/remotion" --browser $chrome --silent
```

验证 B 版时，使用新作业目录，将 `--silent` 换成 `--runtime $bRuntime --showreel-scripts $showreel`。`$bRuntime` 指向已配置的 B 版 runtime JSON，`$showreel` 指向当前基线需要的 motion-showreel 脚本目录，安装方式见 [公开 CI](../../.github/workflows/main-media-reproduction.yml)。

首轮生成 `audio/candidate/voice.wav`、实测 cue 和 `audio/candidate/continuity-review.json`。按原速对照 B 版参考与 `narration.json` 中的口播，核对句界、术语和尾音。通过后填写 `listening: "passed_1x"`、`reviewer` 和 `note`。使用同一个 `--job` 及原有参数，加上 `--voice-review "$work/main-reproduction/audio/candidate/continuity-review.json"` 继续。核对正式回执的 `selected_voice` 为 `b-male-v1`，再试听 `delivery/video.mp4`。[声音制作](../../skills/news-to-video/references/audio-production.md)

每步成功后继续。失败时阅读对应错误，使用新的空作业目录重跑。两种模式都封存镜头、编码成片、原速播放并检查抽帧，输出 MP4、SRT、两镜前中后六张抽帧和 `reproduction.json`。B 版模式使用 `production.py new` 冻结干声和正式制作，另写正式回执。

静音样例期望 1920×1080、24 fps、237 帧、两条 SRT、完整解码和零值音轨。两种模式检查 y904 以上的 2D 和 3D 编码像素及字幕区可见性。B 版模式按实测时长排帧，并校验输出干声与冻结输入的 SHA-256 一致。
