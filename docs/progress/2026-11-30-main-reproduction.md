# main 混合镜头与公开复现

2026-11-30 · EXP-11

`production.py new` 和 `revalidate` 使用 main 的生效或显式候选基线。正式 IDC 合成绑定带声样片、二维与三维可编辑源、选定镜头窗口和封存帧。旧项目按显式历史复现入口执行。

[固定样例与支持矩阵](../../examples/main-reproduction/README.md)用已公开的两句合成干声重建两镜 Blender 和 SVG 混合画面，核对冻结 WAV、SRT、1080p／24 fps、完整解码、字幕轨、逐镜抽帧及正式回执。CI 通过对应提交的 [Actions 运行记录](https://github.com/leongaooo/daily-media-lab/actions/workflows/main-media-reproduction.yml)提供独立 Windows 环境证据。

本轮样例覆盖技术链路。实际听感、手机、连续人眼观看以及独立 NVIDIA 机器上的新声安装各有独立的验收条件。

首轮远端复验揭示两项环境差异。Windows 英文运行器使用 CP1252 输出中文回执失败，样例子进程现显式启用 UTF-8。Ubuntu 单测原先隐式依赖主机已安装的 Remotion，现用临时文件核验路径，真实 Remotion 仍由 Windows 工作流执行。样例以正式输出的第 80 帧字幕边界 3.333 秒为准，公开原始 cue 仍为 3.3435 秒。

### 默认音色与固定样例

提交 `c98a485` 的公开下载包实际使用叔傅，用户试听确认与本地 B 版不同，B 版声音验收失败。复现脚本现默认从授权 B runtime 实际合成，公开 Windows 工作流显式选择叔傅并在 Summary 及 Artifact 名称标明实际音色。

公开生效基线 `2026.11.30-1` 默认 `b-male-v1`，与本机使用同一套参考校验、Base 模型及 1.15 倍处理。维护者在 Windows 从公开检出以获授权的本机参考实际合成。已有叔傅冻结干声通过 `--voice qwen-uncle-fu-v1` 接入同一正式入口。固定样例检查 B 版默认值，再用显式叔傅完成合成并在回执中记录实际选择。独立 NVIDIA 机器上的 B 版新安装仍待验证。
