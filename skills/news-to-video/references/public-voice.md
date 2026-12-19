# B 版男声运行配置

main 的新配音使用 `b-male-v1`。准备经授权取得的原版参考，以及固定的 Qwen3-TTS Base 模型。新配置可选择 [0.6B Base](../assets/runtime-lock-0.6b.json)，已配置的 [1.7B Base](../assets/runtime-lock.json) 继续按原模型运行。默认以 1.15 倍保留音高，冻结干声在合成时按 1.0 倍播放。参考 WAV、参考文字、权重与运行配置在仓库外管理。

准备渲染和 Qwen 的独立 Python 环境，分别按 [渲染依赖](../assets/requirements.txt) 和 [Qwen 依赖](../assets/requirements-qwen.txt) 安装。准备固定模型、对应的 CUDA 环境、中文字体和 FFprobe。在仓库根执行：

```powershell
& $renderPython skills/news-to-video/scripts/setup_runtime.py `
  --cache $bCache --font $font --render-python $renderPython `
  --tts-python $ttsPython --model $bModel `
  --reference $bReferenceWav --reference-text $bReferenceText
$bRuntime = Join-Path $bCache 'runtime.json'
& $renderPython skills/news-to-video/scripts/check_runtime.py --runtime $bRuntime
```

把 `$bModel` 指向对应的 Base 模型目录。设置入口识别模型规格并核验模型及授权参考，校验通过后才写入运行配置。0.6B 首次计算的固定参考提示会存到私有 profile 旁的 `prompt-cache/`，匹配时跨批和跨期复用。每段新文本仍按原采样和后处理设置合成。不要发布提示缓存。新环境还需实际执行冻结合成。运行步骤见 [main 制作规范](production-baseline.md) 和[两镜复现](../../../examples/main-reproduction/README.md)，其中静音模式只验证画面和字幕。
