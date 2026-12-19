"""Store compact B voice conditioning beside its private runtime profile."""

from importlib.metadata import version
import os
from pathlib import Path
import tempfile

import soundfile as sf

from voice_backend import audio_key


def create_prompt(model, profile):
    reference, reference_rate = sf.read(profile["reference_audio"], dtype="float32")
    return model.create_voice_clone_prompt(
        ref_audio=(reference, reference_rate),
        ref_text=profile["reference_text"],
        x_vector_only_mode=False,
    )


def prompt_cache_key(identity):
    # This cache stores only reference conditioning. Narration text, sampling
    # settings, tempo and denoise affect the later stages, not this prompt.
    return audio_key(
        "compact-b-icl-bfloat16-sdpa-cuda-v1",
        {
            "model": identity["model"],
            "revision": identity["model_revision"],
            "model_sha256": identity["model_sha256"],
            "reference_sha256": identity["reference_sha256"],
            "reference_text_sha256": identity["reference_text_sha256"],
            "versions": {
                name: version(name) for name in ("qwen-tts", "torch", "transformers")
            },
        },
    )


def load_cached_prompt(path, key, reference_text):
    import torch
    from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
    from safetensors import safe_open

    with safe_open(path, framework="pt", device="cpu") as cache:
        if cache.metadata() != {"identity": key} or set(cache.keys()) != {
            "ref_code",
            "speaker_embedding",
        }:
            raise ValueError("Unexpected B prompt cache identity or tensors")
        ref_code = cache.get_tensor("ref_code")
        speaker_embedding = cache.get_tensor("speaker_embedding")
    if (
        ref_code.dtype != torch.long
        or ref_code.ndim != 2
        or ref_code.shape[0] == 0
        or ref_code.shape[1] != 16
        or speaker_embedding.dtype != torch.bfloat16
        or speaker_embedding.shape != (1024,)
        or not torch.isfinite(speaker_embedding).all()
    ):
        raise ValueError("Unexpected B prompt cache tensor shape, type or values")
    return [
        VoiceClonePromptItem(
            ref_code=ref_code.to("cuda:0"),
            ref_spk_embedding=speaker_embedding.to("cuda:0"),
            x_vector_only_mode=False,
            icl_mode=True,
            ref_text=reference_text,
        )
    ]


def compact_prompt(model, profile, identity, profile_path):
    """Share the fixed reference across batches and jobs with this private profile."""
    from safetensors import SafetensorError
    from safetensors.torch import save_file

    key = prompt_cache_key(identity)
    target = profile_path.resolve().parent / "prompt-cache" / f"{key}.safetensors"
    if target.is_file():
        try:
            cached = load_cached_prompt(target, key, profile["reference_text"])
        except (FileNotFoundError, SafetensorError, ValueError):
            print("B voice prompt cache invalid; regenerating it", flush=True)
        else:
            print("B voice prompt cache hit", flush=True)
            return cached
    target.parent.mkdir(exist_ok=True)
    (item,) = create_prompt(model, profile)
    tensors = {
        "ref_code": item.ref_code.detach().cpu().contiguous(),
        "speaker_embedding": item.ref_spk_embedding.detach().cpu().contiguous(),
    }
    # Publish only a complete file. Separate processes can generate equivalent
    # prompts concurrently without sharing a partial filename.
    fd, filename = tempfile.mkstemp(dir=target.parent, suffix=".partial")
    os.close(fd)
    temporary = Path(filename)
    try:
        save_file(tensors, temporary, metadata={"identity": key})
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    print("B voice prompt cache generated", flush=True)
    return [item]
