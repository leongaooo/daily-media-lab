"""Bind and assemble the IDC closing card after the frozen narration timeline."""

import io
import math
from pathlib import Path
from shutil import copyfile
import subprocess

from episode import file_identity, read_json
from idc_bookends import FRAME_SAMPLES, FPS, RATE, decoded_audio, ffmpeg, picture_frames

TAIL_FRAMES = 132
MUSIC_LEAD_FRAMES = 14
FULL_CARD_FRAME = 36
GAIN_DB = -16


def display_copy(closing):
    """Require edition-specific follow-up items instead of repeating generic claims."""
    required = {"subject", "tracking"}
    if (
        not isinstance(closing, dict)
        or not required <= closing.keys()
        or closing.keys() - (required | {"score_track_id"})
    ):
        raise ValueError(
            "IDC centered tail requires idc_editorial.closing subject and tracking"
        )
    subject, tracking = closing["subject"], closing["tracking"]
    if not isinstance(tracking, list) or not 1 <= len(tracking) <= 3:
        raise ValueError("IDC centered tail needs one to three tracking items")
    for value, maximum in [(subject, 22), *((item, 12) for item in tracking)]:
        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value) > maximum
            or not value.isprintable()
            or len(value.splitlines()) != 1
        ):
            raise ValueError("IDC centered tail needs short, single-line tracking copy")
    lines = [item.strip() for item in tracking]
    if len(set(lines)) != len(lines):
        raise ValueError("IDC centered tail tracking items must be distinct")
    result = {"subject": subject.strip(), "tracking": lines}
    if "score_track_id" in closing:
        track_id = closing["score_track_id"]
        if (
            not isinstance(track_id, str)
            or not track_id
            or track_id != track_id.strip()
        ):
            raise ValueError(
                "IDC centered-tail score_track_id must be a nonblank track ID"
            )
        result["score_track_id"] = track_id
    return result


def prepare(project, project_root, packages, baseline, runtime_path):
    """Resolve the current edition's copy, configured score identity and fonts."""
    if baseline.document.get("idc_inline_tail") != "centered" or not any(
        item["domain"] == "idc" for item in packages
    ):
        return None

    from idc_inline_card import layers
    from idc_music_rotation import select_score

    closing = display_copy(project["idc_editorial"].get("closing"))
    runtime = read_json(runtime_path)
    regular = file_identity(project_root / project.get("font", runtime.get("font", "")))
    bold_config = runtime.get("idc_tail_bold_font")
    bold = file_identity(runtime_path.parent / bold_config) if bold_config else regular
    layers(closing, regular["path"], bold["path"])

    track_id = closing.get("score_track_id")
    selection = select_score(baseline, project, runtime_path, track_id=track_id)
    local_policy = baseline.asset_directory / "idc-bookend-music.local.json"
    if selection:
        policy, rotation = selection
        music_path = Path(policy["path"])
    elif local_policy.is_file():
        policy = read_json(local_policy)
        music_path = local_policy.parent / policy["path"]
        rotation = None
    else:
        policy = runtime.get("idc_bookend_music", {})
        music_path = runtime_path.parent / policy.get("path", "")
        rotation = None
    if not all(
        isinstance(policy.get(key), str) and policy[key].strip()
        for key in ("path", "attribution", "rights", "sha256")
    ):
        raise ValueError("IDC centered tail needs a trusted, SHA-256 pinned score")
    if track_id is not None and policy.get("id") != track_id:
        raise ValueError(
            f"IDC score track is absent from trusted configuration: {track_id}"
        )
    identity = file_identity(music_path)
    if identity["sha256"] != policy["sha256"]:
        raise ValueError(
            "IDC centered-tail score does not match the configured SHA-256"
        )
    offset = policy.get("source_start_seconds", 0)
    if type(offset) not in (int, float) or not math.isfinite(offset) or offset < 0:
        raise ValueError(
            "IDC centered-tail music needs a finite nonnegative start time"
        )

    score = {
        "file": identity,
        "attribution": policy["attribution"],
        "rights": policy["rights"],
        "start_sample": round(offset * RATE),
        "rotation": rotation,
    }
    for key in ("id", "source_url", "license_url"):
        if key in policy:
            score[key] = policy[key]
    return {
        "copy": closing,
        "font": regular,
        "bold_font": bold,
        "score": score,
    }


def mix_tail(body_audio, score_pcm, body_frames, offset):
    """Overlap the score by at most 14 frames and leave the body mix at unity."""
    import numpy as np

    from sound_tracks import fade_music

    body_samples = body_frames * FRAME_SAMPLES
    if not body_samples - FRAME_SAMPLES <= len(body_audio) <= body_samples:
        raise ValueError("IDC mix and frozen body frame span differ")
    total = body_samples + TAIL_FRAMES * FRAME_SAMPLES
    start = max(0, body_samples - MUSIC_LEAD_FRAMES * FRAME_SAMPLES)
    length = total - start
    score_end = offset + length
    if score_end > len(score_pcm):
        raise ValueError("IDC centered-tail excerpt exceeds its source")
    score = score_pcm[offset:score_end].copy()
    score *= 10 ** (GAIN_DB / 20)
    # Match the audition envelope; leave the last 0.23 s as a settled tail.
    silent_end = round(0.233333333 * RATE)
    fade_music(score[:-silent_end], round(1.1 * RATE), round(2.3 * RATE))
    score[-silent_end:] = 0
    if not np.isfinite(score).all() or float(np.max(np.abs(score))) < 0.001:
        raise ValueError("IDC centered-tail score excerpt is silent or invalid")
    result = np.zeros((total, 2), dtype="float32")
    result[: len(body_audio)] = body_audio
    result[start:] += score
    if not np.isfinite(result).all() or float(np.max(np.abs(result))) >= 1:
        raise ValueError("IDC centered-tail mix has invalid samples or clips")
    return result, start


def encode_card(path, last_news, inputs):
    import imageio_ffmpeg
    from PIL import Image

    from idc_inline_card import frames

    parameters = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-video_size",
        "1920x1080",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "11",
        "-pix_fmt",
        "yuv420p",
        str(path),
    ]
    with (
        Image.open(io.BytesIO(last_news)) as picture,
        subprocess.Popen(parameters, stdin=subprocess.PIPE) as encoder,
    ):
        for pixels in frames(
            picture,
            inputs["copy"],
            inputs["font"]["path"],
            inputs["bold_font"]["path"],
            TAIL_FRAMES,
        ):
            encoder.stdin.write(pixels)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise ValueError("IDC centered card encoding failed")


def compose(inputs, body, output, validation):
    """Encode and verify the assembled picture, speech-free tail and soundtrack."""
    import numpy as np
    import soundfile as sf

    body_video = body / "video.mp4"
    body_frames = validation[validation["visual_engine"]]["picture_frame_count"]
    picture = ffmpeg(
        "-i",
        body_video,
        "-vf",
        f"select=eq(n\\,{body_frames - 1})",
        "-frames:v",
        1,
        "-f",
        "image2pipe",
        "-vcodec",
        "png",
        "pipe:1",
        capture=True,
    )
    tail = body / "idc-centered-card.mp4"
    encode_card(tail, picture, inputs)
    music = inputs["score"]
    assembled, music_start = mix_tail(
        decoded_audio(body / "mix.wav"),
        decoded_audio(music["file"]["path"]),
        body_frames,
        music["start_sample"],
    )
    mix = output / "mix.wav"
    sf.write(mix, assembled, RATE, subtype="PCM_24")
    filter_graph = (
        "[0:v]settb=1/24,setpts=N,setsar=1[body];"
        "[1:v]settb=1/24,setpts=N,setsar=1[tail];"
        "[body][tail]concat=n=2:v=1:a=0,settb=1/24,setpts=N[v]"
    )
    video = output / "video.mp4"
    ffmpeg(
        "-i",
        body_video,
        "-i",
        tail,
        "-i",
        mix,
        "-filter_complex",
        filter_graph,
        "-map",
        "[v]",
        "-map",
        "2:a:0",
        "-map_metadata",
        "-1",
        "-r",
        FPS,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-bf",
        0,
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-movflags",
        "+faststart",
        video,
    )
    picture_frames(video, body_frames + TAIL_FRAMES)
    ffmpeg("-xerror", "-i", video, "-map", "0:a:0", "-f", "null", "-")
    encoded = decoded_audio(video)
    if not len(assembled) <= len(encoded) < len(assembled) + 1024:
        raise ValueError("IDC centered-tail encoded audio misses its planned duration")
    encoded = encoded[: len(assembled)]
    peak = float(np.max(np.abs(encoded)))
    error = float(np.sqrt(np.mean((encoded - assembled) ** 2)))
    if not math.isfinite(peak) or peak >= 1 or error > 0.024:
        raise ValueError("IDC centered-tail AAC differs from the verified mix")
    for name in ("captions.srt", "timeline.json", "voice.wav", "motion-report.json"):
        copyfile(body / name, output / name)

    review = output / "closing-review"
    review.mkdir(exist_ok=True)
    stills = []
    for frame in (body_frames - 1, body_frames, body_frames + FULL_CARD_FRAME):
        target = review / f"frame-{frame:06}.png"
        ffmpeg(
            "-i",
            video,
            "-vf",
            f"select=eq(n\\,{frame})",
            "-frames:v",
            1,
            target,
        )
        stills.append(file_identity(target))
    return {
        "body_frames": body_frames,
        "tail_frames": TAIL_FRAMES,
        "frame_count": body_frames + TAIL_FRAMES,
        "full_card_frame": body_frames + FULL_CARD_FRAME,
        "music_start_sample": music_start,
        "music_rate": RATE,
        "encoded_peak": peak,
        "encoded_audio_rmse": error,
        "cut_frames": stills,
        "video": file_identity(video),
        "captions": file_identity(output / "captions.srt"),
        "mix": file_identity(mix),
        "body_validation": file_identity(body / "validation.json"),
        "full_decode_passed": True,
    }
