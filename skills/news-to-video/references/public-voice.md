# B 版男声运行配置

main 的新配音使用 `b-male-v1`，通过经授权取得的原版参考驱动 Qwen3-TTS 1.7B Base。默认以 1.15 倍保留音高，冻结干声在合成时按 1.0 倍播放。模型版本和权重哈希见 [runtime-lock.json](../assets/runtime-lock.json)。参考 WAV、参考文字、权重与运行配置在仓库外管理。

准备渲染和 Qwen 的独立 Python 环境，分别按 [渲染依赖](../assets/requirements.txt) 和 [Qwen 依赖](../assets/requirements-qwen.txt) 安装。准备固定模型、对应的 CUDA 环境、中文字体和 FFprobe。在仓库根执行：

```powershell
& $renderPython skills/news-to-video/scripts/setup_runtime.py `
  --cache $bCache --font $font --render-python $renderPython `
  --tts-python $ttsPython --model $bModel `
  --reference $bReferenceWav --reference-text $bReferenceText
$bRuntime = Join-Path $bCache 'runtime.json'
& $renderPython skills/news-to-video/scripts/check_runtime.py --runtime $bRuntime
```

设置入口检查授权参考与既定身份是否匹配，校验通过后才写入运行配置。新环境还需实际执行冻结合成。运行步骤见 [main 制作规范](production-baseline.md) 和[两镜复现](../../../examples/main-reproduction/README.md)，其中静音模式只验证画面和字幕。
