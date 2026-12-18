"""Assemble the formal IDC delivery around the validated production body."""

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess

from episode import atomic_json, file_identity, read_json, verify_identity

FPS = 24
RATE = 48000
FRAME_SAMPLES = RATE // FPS
BOOKEND_FRAMES = {"opening": 9 * FPS, "closing": 7 * FPS}
POLICY_NAME = "idc-bookend-music.local.json"
PICTURE_POLICY_NAME = "idc-bookend-picture.local.json"
MUSIC_SETTINGS = {"source_start", "fade_in_seconds", "fade_out_seconds", "gain_db"}
PICTURE_SETTINGS = {"path", "sha256", "frames"}


@dataclass(frozen=True)
class Bookends:
    music: dict
    opening: dict
    closing: dict
    visual_policy: dict | None = None

    def inputs(self):
        inputs = {"music": self.music, "opening": self.opening, "closing": self.closing}
        if self.visual_policy:
            inputs["visual_policy"] = self.visual_policy
        return inputs


def fixed_pictures(baseline, runtime_path):
    """Resolve the trusted packaging policy outside the per-episode project."""
    path = baseline.asset_directory / PICTURE_POLICY_NAME
    if not path.is_file():
        runtime = read_json(runtime_path) if runtime_path.is_file() else {}
        configured = runtime.get("idc_bookend_picture_policy")
        if not isinstance(configured, str) or not configured.strip():
            raise ValueError("Configure a trusted IDC fixed picture policy")
        path = runtime_path.parent / configured
    identity = file_identity(path)
    policy = read_json(path)
    verify_identity(identity)
    if (
        policy.get("schema_version") != 1
        or not isinstance(policy.get("asset_id"), str)
        or not policy["asset_id"].strip()
        or set(policy.get("pictures", {})) != BOOKEND_FRAMES.keys()
    ):
        raise ValueError("Invalid IDC fixed picture policy")
    return (
        path.parent,
        policy["pictures"],
        {
            "asset_id": policy["asset_id"],
            "policy": identity,
        },
    )


def prepare(project, root, packages, baseline, runtime_path, *, historical=False):
    """Bind separate picture segments and a configured score before rendering."""
    if not baseline.document.get("idc_bookends") or not any(
        package["domain"] == "idc" for package in packages
    ):
        return None

    config = project.get("idc_bookends")
    if not isinstance(config, dict) or set(config) != {"opening", "closing"}:
        raise ValueError("IDC production requires opening and closing in idc_bookends")
    fixed = (
        baseline.document.get("idc_bookend_visuals") == "sealed_assets"
        and not historical
    )
    visual_policy = None
    pictures = config
    picture_root = root
    if fixed:
        for name, row in config.items():
            if not isinstance(row, dict) or set(row) != MUSIC_SETTINGS:
                raise ValueError(
                    f"IDC {name} uses fixed column artwork. "
                    "Keep only music settings in project idc_bookends."
                )
        picture_root, pictures, visual_policy = fixed_pictures(baseline, runtime_path)
    from idc_music_rotation import select_score

    selection = select_score(baseline, project, runtime_path)
    managed = baseline.asset_directory / POLICY_NAME
    policy = (
        selection[0]
        if selection
        else (
            read_json(managed)
            if managed.is_file()
            else read_json(runtime_path).get("idc_bookend_music", {})
        )
    )
    checksum = policy.get("sha256")
    if not isinstance(checksum, str) or not re.fullmatch(r"[a-f0-9]{64}", checksum):
        raise ValueError("Configure a SHA-256 pinned IDC bookend score")
    if not all(
        isinstance(policy.get(key), str) and policy[key].strip()
        for key in ("path", "attribution", "rights")
    ):
        raise ValueError("IDC score requires a path, attribution and usage rights")
    policy_root = (
        managed.parent if selection or managed.is_file() else runtime_path.parent
    )
    music = file_identity(policy_root / policy["path"])
    if music["sha256"] != checksum:
        raise ValueError("IDC bookend score SHA-256 differs from the managed identity")
    music.update(attribution=policy["attribution"], rights=policy["rights"])
    if selection:
        music["rotation"] = selection[1]
        for key in ("source_url", "license_url"):
            if key in policy:
                music[key] = policy[key]

    from sound_tracks import bounded_number, music_window

    segments = {}
    for name in ("opening", "closing"):
        row = config[name]
        picture_row = pictures[name]
        required = PICTURE_SETTINGS if fixed else MUSIC_SETTINGS | PICTURE_SETTINGS
        if not isinstance(picture_row, dict) or set(picture_row) != required:
            raise ValueError(f"Invalid IDC {name} picture and music configuration")
        count = picture_row["frames"]
        gain = row["gain_db"]
        if type(count) is not int or count < 2:
            raise ValueError(f"IDC {name} needs a positive frame span")
        expected = BOOKEND_FRAMES[name]
        if not historical and count != expected:
            raise ValueError(
                f"IDC {name} must be {expected} frames ({expected // FPS} s)"
            )
        if not bounded_number(-gain if type(gain) in (int, float) else None, 80):
            raise ValueError(f"IDC {name} music gain must be between -80 and 0 dB")
        picture = file_identity(picture_root / picture_row["path"])
        if picture["sha256"] != picture_row["sha256"]:
            label = "fixed" if fixed else "project"
            raise ValueError(f"IDC {name} {label} picture checksum mismatch")
        offset, edges = music_window(row, RATE, count * FRAME_SAMPLES)
        if min(edges) < 2:
            raise ValueError(f"IDC {name} requires audible music with two fades")
        segments[name] = {
            "picture": picture,
            "frames": count,
            "source_start_sample": round(offset * RATE),
            "fade_samples": list(edges),
            "gain_db": gain,
        }
    if (
        segments["opening"]["picture"]["sha256"]
        == segments["closing"]["picture"]["sha256"]
    ):
        raise ValueError("IDC opening and closing need independent picture segments")
    return Bookends(music, segments["opening"], segments["closing"], visual_policy)


def ffmpeg(*arguments, capture=False):
    import imageio_ffmpeg

    result = subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-nostdin",
            "-v",
            "error",
            "-y",
            *map(str, arguments),
        ],
        stdout=subprocess.PIPE if capture else None,
        check=True,
    )
    return result.stdout


def picture_frames(path, count):
    """Check the common concat contract and retain hashes of decoded pixels."""
    result = (
        ffmpeg(
            "-xerror",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-fps_mode",
            "passthrough",
            "-f",
            "framemd5",
            "pipe:1",
            capture=True,
        )
        .decode("ascii")
        .splitlines()
    )
    if not {"#tb 0: 1/24", "#dimensions 0: 1920x1080", "#codec_id 0: rawvideo"} <= set(
        result
    ):
        raise ValueError(f"IDC picture must be 1920x1080 at 24 fps: {path}")
    rows = [line.split(",") for line in result if not line.startswith("#")]
    if len(rows) != count or [int(row[2]) for row in rows] != list(range(count)):
        raise ValueError(f"IDC picture duration or frame timestamps differ: {path}")
    return [row[-1].strip() for row in rows]


def decoded_audio(path):
    import numpy as np

    raw = ffmpeg(
        "-i",
        path,
        "-map",
        "0:a:0",
        "-ar",
        RATE,
        "-ac",
        2,
        "-f",
        "f32le",
        "pipe:1",
        capture=True,
    )
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2)


def excerpt(music, segment):
    import numpy as np
    from sound_tracks import fade_music

    offset = segment["source_start_sample"]
    count = segment["frames"] * FRAME_SAMPLES
    if offset + count > len(music):
        raise ValueError("IDC score excerpt exceeds the source")
    layer = music[offset : offset + count].copy()
    layer *= 10 ** (segment["gain_db"] / 20)
    fade_music(layer, *segment["fade_samples"])
    if not np.isfinite(layer).all() or np.max(np.abs(layer)) < 0.01:
        raise ValueError("IDC score excerpt is silent or invalid")
    return layer


def compose(bookends, body, output, validation):
    """Mux the two bookends, retain the validated body, and verify the encoded result."""
    import numpy as np
    import soundfile as sf
    from render import stamp

    for segment in (bookends.opening, bookends.closing):
        verify_identity(segment["picture"])
    verify_identity({key: bookends.music[key] for key in ("path", "sha256", "bytes")})
    info = sf.info(bookends.music["path"])
    if info.samplerate != RATE or info.channels != 2:
        raise ValueError("IDC score needs a 48 kHz stereo WAV master")
    rotation = bookends.music.get("rotation")
    if rotation:
        score_pcm = ffmpeg(
            "-i",
            bookends.music["path"],
            "-map",
            "0:a:0",
            "-af",
            "highpass=f=70,equalizer=f=220:t=q:w=0.8:g=-2",
            "-f",
            "f32le",
            "pipe:1",
            capture=True,
        )
        music = np.frombuffer(score_pcm, dtype="<f4").reshape(-1, 2)
    else:
        music, _ = sf.read(bookends.music["path"], dtype="float32", always_2d=True)
    engine = validation.get("visual_engine", "remotion_editorial")
    body_frames = validation[engine]["picture_frame_count"]
    body_audio = decoded_audio(body / "mix.wav")
    body_samples = body_frames * FRAME_SAMPLES
    # The last picture frame may extend beyond the original audio by one frame.
    if not body_samples - FRAME_SAMPLES <= len(body_audio) <= body_samples:
        raise ValueError("IDC body mix length differs from the approved frame span")
    body_audio = np.pad(body_audio, ((0, body_samples - len(body_audio)), (0, 0)))
    open_samples = bookends.opening["frames"] * FRAME_SAMPLES
    close_samples = bookends.closing["frames"] * FRAME_SAMPLES
    cut_samples = [open_samples, open_samples + body_samples]
    cues = read_json(body / "timeline.json")
    rotation_metrics = None
    if rotation:
        from idc_music_rotation import mix_rotation

        # Refuse an existing body bed or sound event before adding the rotation.
        from music_mixer import narration as align_narration

        verified_dry = align_narration(
            body / "voice.wav", body_samples, 0, body_samples
        )
        if np.max(np.abs(verified_dry - body_audio)) > 2**-20:
            raise ValueError("IDC rotation requires a dry narration-only body")
        assembled, bed, rotation_metrics = mix_rotation(
            music,
            body_audio,
            cues,
            cut_samples,
            cut_samples[-1] + close_samples,
            RATE,
            rotation,
        )
        sf.write(output / "music-bed.wav", bed, RATE, subtype="PCM_24")
    else:
        opening = excerpt(music, bookends.opening)
        closing = excerpt(music, bookends.closing)
        assembled = np.concatenate((opening, body_audio, closing))
    if not np.isfinite(assembled).all() or np.max(np.abs(assembled)) >= 1:
        raise ValueError("IDC complete mix is non-finite or clips")
    sf.write(output / "mix.wav", assembled, RATE, subtype="PCM_24")

    cuts = [bookends.opening["frames"], bookends.opening["frames"] + body_frames]
    counts = (cuts[0], body_frames, bookends.closing["frames"])
    sources = (
        bookends.opening["picture"]["path"],
        body / "video.mp4",
        bookends.closing["picture"]["path"],
    )
    expected = []
    playlist = ["ffconcat version 1.0"]
    for name, source, count in zip(
        ("opening", "body", "closing"), sources, counts, strict=True
    ):
        expected.extend(picture_frames(source, count))
        # Normalize MP4 track timescales before joining verified H.264 picture streams.
        target = f"{name}.mp4"
        ffmpeg(
            "-i",
            source,
            "-map",
            "0:v:0",
            "-c:v",
            "copy",
            "-video_track_timescale",
            90000,
            body / f"bookend-{target}",
        )
        playlist.extend((f"file 'bookend-{target}'", f"duration {count / FPS:.9f}"))
    playlist_path = body / "bookends.ffconcat"
    playlist_path.write_text("\n".join(playlist) + "\n", encoding="ascii")
    video = output / "video.mp4"
    ffmpeg(
        "-f",
        "concat",
        "-i",
        playlist_path,
        "-i",
        output / "mix.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        "-movflags",
        "+faststart",
        video,
    )
    if picture_frames(video, sum(counts)) != expected:
        raise ValueError("IDC encoded picture changed in the opening, body or closing")
    ffmpeg("-xerror", "-i", video, "-map", "0:a:0", "-f", "null", "-")
    decoded = decoded_audio(video)
    if len(decoded) < len(assembled) or len(decoded) - len(assembled) >= 1024:
        raise ValueError("IDC encoded mix duration differs from the frame timeline")
    decoded = decoded[: len(assembled)]
    peak = float(np.max(np.abs(decoded)))
    windows = (
        (0, cut_samples[0]),
        (cut_samples[0], cut_samples[1]),
        (cut_samples[1], len(assembled)),
    )
    errors = [
        float(np.sqrt(np.mean((decoded[start:end] - assembled[start:end]) ** 2)))
        for start, end in windows
    ]
    if peak >= 1 or max(errors) > 0.024:
        raise ValueError(
            "IDC encoded sound differs from the opening, body or closing mix"
        )

    # AAC may add padding. Compare the decoded samples only on the programme timeline.
    boundary = RATE // 20
    edge_rms = [
        float(
            np.sqrt(np.mean(decoded[cut_samples[0] - boundary : cut_samples[0]] ** 2))
        ),
        float(
            np.sqrt(np.mean(decoded[cut_samples[1] : cut_samples[1] + boundary] ** 2))
        ),
    ]
    if rotation_metrics is None and max(edge_rms) > 0.035:
        raise ValueError("IDC music does not settle at the two encoded cuts")

    for cue in cues:
        for edge in ("start", "end"):
            cue[f"{edge}_frame"] += cuts[0]
            cue[edge] = cue[f"{edge}_frame"] / FPS
    atomic_json(output / "timeline.json", cues)
    captions = output / "captions.srt"
    captions.write_text(
        "\n".join(
            f"{index}\n{stamp(cue['start'])} --> {stamp(cue['end'])}\n{cue['text']}\n"
            for index, cue in enumerate(cues, start=1)
        ),
        encoding="utf-8-sig",
    )
    review = output / "bookend-review"
    review.mkdir(exist_ok=True)
    cut_frames = []
    for frame in (cuts[0] - 1, cuts[0], cuts[1] - 1, cuts[1]):
        target = review / f"frame-{frame:06d}.png"
        target.unlink(missing_ok=True)
        # H.264 segments can switch stream properties at a cut. Keep the
        # filter's frame index global and require the requested image on disk.
        ffmpeg(
            "-reinit_filter",
            0,
            "-i",
            video,
            "-vf",
            f"select=eq(n\\,{frame})",
            "-fps_mode",
            "passthrough",
            "-frames:v",
            1,
            target,
        )
        cut_frames.append(file_identity(target))
    return {
        "inputs": bookends.inputs(),
        "cuts": cuts,
        "frame_count": sum(counts),
        "body_frame_count": body_frames,
        "caption_count": len(cues),
        "picture_pixels_preserved": True,
        "encoded_audio_rmse": errors,
        "encoded_peak": peak,
        "music_side_cut_rms": edge_rms,
        **(
            {
                "score_rotation": rotation_metrics,
                "music_bed": file_identity(output / "music-bed.wav"),
            }
            if rotation_metrics
            else {}
        ),
        "cut_frames": cut_frames,
        "video": file_identity(video),
        "captions": file_identity(captions),
        "mix": file_identity(output / "mix.wav"),
        "body_validation": file_identity(body / "validation.json"),
        "full_decode_passed": True,
    }
