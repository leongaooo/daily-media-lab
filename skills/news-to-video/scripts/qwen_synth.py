"""仅由已配置的 Qwen 解释器运行；参考人声不出本机，无换声回退。"""

import argparse
import gc
import json
import os
from pathlib import Path

import numpy as np
import soundfile as sf

from qwen_weights import load_qwen_weights
from qwen_prompt import compact_prompt, create_prompt
from voice_backend import COMPACT_MODEL, load_profile, read_json


def prepare_audio(audio, sample_rate):
    """沿用已认可 B 样音的边界裁静音和峰值处理，不改音高或播放速度。"""
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim != 1 or len(audio) < sample_rate // 5 or not np.isfinite(audio).all():
        raise ValueError("Qwen produced empty, short or non-finite speech")
    active = np.flatnonzero(np.abs(audio) > 0.003)
    if not len(active):
        raise ValueError("Qwen produced silence")
    left = max(0, active[0] - int(0.12 * sample_rate))
    right = min(len(audio), active[-1] + int(0.20 * sample_rate))
    audio = audio[left:right].copy()
    audio *= min(0.89 / max(float(np.max(np.abs(audio))), 1e-6), 3.0)
    return audio


def run(request_path, check_only=False):
    # 离线标志须在导入 transformers 前设置；缺模型时明确失败。
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import torch
    from qwen_tts import Qwen3TTSModel

    request = read_json(request_path)
    profile, identity = load_profile(request["runtime"], verify_weights=False)
    if not torch.cuda.is_available():
        raise RuntimeError(
            "The configured B backend requires CUDA; no fallback voice is allowed"
        )
    if check_only:
        print(
            json.dumps(
                {
                    "ok": True,
                    "voice_id": identity["voice_id"],
                    "cuda": torch.cuda.get_device_name(0),
                }
            )
        )
        return
    compact = profile.get("model_variant") == COMPACT_MODEL
    torch.set_num_threads(4 if compact else 6)
    print("Loading the sole approved B voice backend", flush=True)
    model = load_qwen_weights(
        Qwen3TTSModel.from_pretrained,
        profile["model_dir"],
        device_map="cuda:0" if compact else "cpu",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        local_files_only=True,
    )
    if compact:
        prompt = compact_prompt(
            model, profile, identity, Path(request["runtime"]["voice_profile"])
        )
    else:
        device = torch.device("cuda:0")
        model.model.to(device)
        model.device = device
        # 语音 tokenizer 是包装对象，不随主 nn.Module 自动搬移。
        tokenizer = model.model.speech_tokenizer
        tokenizer.model.to(device)
        tokenizer.device = device
        prompt = create_prompt(model, profile)
    settings = dict(profile["settings"])
    seed = settings.pop("seed")
    for job in request["jobs"]:
        torch.manual_seed(seed)
        with torch.inference_mode():
            waves, sample_rate = model.generate_voice_clone(
                text=job["text"],
                language="Chinese",
                voice_clone_prompt=prompt,
                non_streaming_mode=True,
                **settings,
            )
        audio = prepare_audio(waves[0], sample_rate)
        path = Path(job["output"])
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".partial.wav")
        sf.write(temporary, audio, sample_rate, subtype="PCM_16")
        temporary.replace(path)
        print(f"B voice synthesized: {job['text']}", flush=True)
        del waves, audio
        gc.collect()
        torch.cuda.empty_cache()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    run(args.request, args.check)
