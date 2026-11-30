"""按明确时间和素材身份混合独立配乐、环境音和音效。"""

from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np

from frozen_audio import file_hash
from music_bed import speech_activity, duck_envelope


def resolve_event_tracks(tracks, events, fps):
    """将导演事件解析为独立轨的绝对时间；不改音频内容或播放倍率。

    事件绑定与旧绝对秒入口互斥，防止图板已经移动而声音仍沿用旧秒数。
    返回新字典，保留 timing 来源供实际混音回执追溯。
    """
    resolved = []
    for track in tracks:
        if "timing" not in track:
            resolved.append(dict(track))
            continue
        if "start" in track or "duration" in track:
            raise ValueError("Event-bound sound cannot also declare absolute timing")
        timing = track["timing"]
        boundaries = []
        for side, default_edge in (("start", "start"), ("end", "end")):
            event_name = timing.get(f"{side}_event")
            edge = timing.get(f"{side}_edge", default_edge)
            offset = timing.get(f"{side}_offset_frames", 0)
            if event_name not in events or edge not in ("start", "end"):
                raise ValueError("Sound timing must reference an existing event edge")
            if type(offset) is not int:
                raise ValueError("Sound event offsets must be integer frames")
            frame = events[event_name][f"{edge}_frame"] + offset
            if type(frame) is not int:
                raise ValueError("Sound events must use integer frames")
            boundaries.append(frame)
        start, end = boundaries
        if start < 0 or end <= start or fps != 24:
            raise ValueError("Sound event interval must be positive at 24fps")
        resolved.append(
            {**track, "start": start / fps, "duration": (end - start) / fps}
        )
    return resolved


def bounded_number(value, maximum):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and np.isfinite(value)
        and 0 <= value <= maximum
    )


def music_window(track, sample_rate, length):
    if "fade_seconds" in track:
        raise ValueError("Music needs separate fade_in_seconds and fade_out_seconds")
    source_start = track.get("source_start", 0)
    if not bounded_number(source_start, float("inf")):
        raise ValueError("Music source_start must be finite and nonnegative")
    fade_in = track.get("fade_in_seconds", 1.05)
    fade_out = track.get("fade_out_seconds", 1.20)
    if not all(bounded_number(value, 10) for value in (fade_in, fade_out)):
        raise ValueError("Music fades must be finite and between 0 and 10 seconds")
    edges = tuple(round(value * sample_rate) for value in (fade_in, fade_out))
    if sum(edges) > length:
        raise ValueError("Music fades overlap; shorten them for this window")
    return source_start, edges


def fade_music(layer, fade_in, fade_out):
    for length, edge in ((fade_in, layer), (fade_out, layer[::-1])):
        # Zero slope at both ends limits hard edges without changing the middle.
        phase = np.linspace(0, np.pi, length)
        edge[:length] *= (0.5 - 0.5 * np.cos(phase))[:, None]


def add_tracks(mixed, voice, sample_rate, tracks, base):
    """音轨使用绝对秒数；无隐式循环/变速，超过片尾或素材不足均拒绝。"""
    result = mixed.copy()
    receipts = []
    active = duck_envelope(speech_activity(voice, sample_rate), sample_rate)
    for track in tracks:
        required = {
            "track_id",
            "path",
            "sha256",
            "kind",
            "start",
            "duration",
            "gain_db",
            "source_url",
            "license",
            "attribution",
            "purpose",
        }
        if not required <= set(track) or track["kind"] not in (
            "ambience",
            "effect",
            "music",
        ):
            raise ValueError(
                "Sound track needs explicit timing, identity, license and narrative purpose"
            )
        if not all(
            track[key] for key in ("source_url", "license", "attribution", "purpose")
        ):
            raise ValueError("Sound track source/rights/purpose cannot be empty")
        start, duration, gain = track["start"], track["duration"], track["gain_db"]
        if not all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and np.isfinite(value)
            for value in (start, duration, gain)
        ):
            raise ValueError("Sound timing and gain must be finite numbers")
        is_music = track["kind"] == "music"
        duck_db = track.get("duck_db", 6)
        if not bounded_number(duck_db, 24):
            raise ValueError("Sound duck must be between 0 and 24 dB")
        begin, length = round(start * sample_rate), round(duration * sample_rate)
        if (
            start < 0
            or duration <= 0
            or begin + length > len(result)
            or not -80 <= gain <= 0
        ):
            raise ValueError("Sound track range or gain invalid")
        source_start, music_fades, linear_fade = 0, None, 0
        if is_music:
            source_start, music_fades = music_window(track, sample_rate, length)
        else:
            fade_seconds = track.get("fade_seconds", 0.12)
            if not bounded_number(fade_seconds, 10):
                raise ValueError("Sound fade must be between 0 and 10 seconds")
            linear_fade = min(round(sample_rate * fade_seconds), length // 2)
        path = Path(base) / track["path"]
        if file_hash(path) != track["sha256"]:
            raise ValueError("Sound track checksum mismatch")
        decoded = subprocess.check_output(
            [
                imageio_ffmpeg.get_ffmpeg_exe(),
                "-v",
                "error",
                "-i",
                str(path),
                "-ac",
                "2",
                "-ar",
                str(sample_rate),
                "-f",
                "f32le",
                "pipe:1",
            ]
        )
        audio = np.frombuffer(decoded, dtype="<f4").reshape(-1, 2)
        if source_start > len(audio) / sample_rate:
            raise ValueError("Music source_start exceeds the source duration")
        source_begin = round(source_start * sample_rate)
        if len(audio) < source_begin + length or not np.isfinite(audio).all():
            raise ValueError("Sound source is too short or invalid; no implicit loop")
        layer = audio[source_begin : source_begin + length] * 10 ** (gain / 20)
        details = {**track, "decoded_samples_used": length, "design_sound": True}
        if music_fades is not None:
            fade_music(layer, *music_fades)
            details.update(
                source_start_sample=source_begin,
                fade_curve="half_cosine",
                fade_in_samples=music_fades[0],
                fade_out_samples=music_fades[1],
            )
        elif linear_fade:
            ramp = np.linspace(0, 1, linear_fade)[:, None]
            layer[:linear_fade] *= ramp
            layer[-linear_fade:] *= ramp[::-1]
        layer *= (10 ** (-duck_db * active[begin : begin + length] / 20))[:, None]
        result[begin : begin + length] += layer
        receipts.append(details)
    if np.max(np.abs(result)) >= 1:
        raise ValueError("Sound design clips the mix; lower explicit track gains")
    return result, receipts
