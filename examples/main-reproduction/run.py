"""Rebuild the IDC fixture with B narration or a silent captioned CI timeline."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
import soundfile

EXAMPLE = Path(__file__).resolve().parent
REPO = EXAMPLE.parents[1]
SKILL = REPO / "skills/news-to-video"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

from episode import ANIMATIC_CHECKS, atomic_json, file_identity, read_json
from frozen_audio import frame_at
from idc_bookends import BOOKEND_FRAMES
from narrative_media import seal
from production_contract import resolve_baseline
from svg_to_png import rasterize

SEGMENTS = [
    {"text": "这是制作流程的复现样本。"},
    {"text": "字幕按实际语音长度生成，并与画面的两个阶段对齐。"},
]
SILENT_SEGMENTS = [
    {"text": "这是制作流程的复现样本。"},
    {"text": "固定时间线检查两个阶段的画面与字幕。"},
]
SILENT_RANGES = ((0, 80), (80, 237))
EPISODE_ID = "public-main-reproduction"
EVIDENCE_ID = "fixture-e1"
CLAIM_ID = "fixture-c1"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def call(*command, capture=False, env=None):
    return subprocess.run(
        [str(value) for value in command],
        check=True,
        stdout=subprocess.PIPE if capture else None,
        env=env,
    ).stdout


def script(name, *args):
    call(sys.executable, "-X", "utf8", SCRIPTS / f"{name}.py", *args)


def prepare_editorial(job, segments):
    package = read_json(REPO / "examples/three-media-minimal/evidence.json")
    item = package["news"][0]
    item["title"] = "公开制作复现"
    item["delta"] = "Synthetic narration and its measured cue timeline."
    evidence = item["evidence"][0]
    evidence["url"] = evidence["url"].replace(
        "infrastructure/proposal", "media/fixture"
    )
    evidence["readable_excerpt"] = item["delta"]
    item["canonical_url"] = evidence["url"]
    item["claims"][0]["text"] = "The sample uses measured cue timing."
    paragraphs = [
        {
            "paragraph_id": f"fixture-p{index}",
            "text": segment["text"],
            "claim_ids": [CLAIM_ID],
        }
        for index, segment in enumerate(segments, start=1)
    ]
    item["paragraphs"] = paragraphs
    atomic_json(job / "package.json", package)
    atomic_json(job / "paragraphs.json", paragraphs)
    plan = {
        "schema_version": 1,
        "episode_id": EPISODE_ID,
        "plan_id": "fixture-plan",
        "question": "公开声音和统一合成入口能否复现？",
        "audience_outcome": "能检查二维、三维、声音、字幕和输出回执。",
        "headline": "公开制作复现",
        "publish_date": "2026-11-30",
        "timezone": "Asia/Shanghai",
        "lane": "technology_operations",
        "format": "how_to",
        "evidence_ids": [EVIDENCE_ID],
        "editorial_package_ids": [package["package_id"]],
        "value_intent": {
            "directions": {
                direction: {
                    "level": "supporting",
                    "reason": "Synthetic regression fixture.",
                }
                for direction in (
                    "content_depth",
                    "content_value",
                    "knowledge_value",
                    "audio_visual_value",
                    "emotion_value",
                )
            },
            "column_identity": {
                "mode": "create",
                "signals": ["Fixture scope"],
                "fit_reason": "Identify the synthetic sample.",
            },
        },
        "expression": {
            "text": "Two cues",
            "visual": "Two mixed shots",
            "sound": "Frozen narration",
            "structure": "Two states",
        },
        "interaction": {"type": "none"},
        "review_policy": "user_requested_only",
    }
    atomic_json(job / "plan.json", plan)
    episode = job / "episode.json"
    script(
        "episode",
        "init",
        episode,
        "--episode-id",
        EPISODE_ID,
        "--request",
        "公开合成回归，场景和装置为虚构。",
        "--package",
        job / "package.json",
        "--editorial-plan",
        job / "plan.json",
    )
    script(
        "episode",
        "draft",
        episode,
        "--revision",
        1,
        "--paragraphs",
        job / "paragraphs.json",
        "--output",
        job / "draft.json",
    )
    script(
        "episode",
        "stage",
        episode,
        "--revision",
        2,
        "--name",
        "editorial_locked",
        "--output",
        job / "draft.json",
        "--evidence",
        "公开声音固定文稿。",
    )


def prepare_silent_audio(job):
    """Supply a silent timeline to exercise the real caption renderer on CI."""
    audio = job / "audio"
    audio.mkdir()
    wave = audio / "voice.wav"
    sample_rate = 24000
    samples = SILENT_RANGES[-1][1] * (sample_rate // 24)
    soundfile.write(wave, np.zeros(samples, dtype=np.int16), sample_rate)
    cues = [
        {"scene": 0, "text": segment["text"], "start": start / 24, "end": end / 24}
        for segment, (start, end) in zip(SILENT_SEGMENTS, SILENT_RANGES, strict=True)
    ]
    atomic_json(audio / "cues.json", cues)
    return cues, {
        "sha256": file_identity(wave)["sha256"],
        "sample_rate": sample_rate,
        "samples": samples,
        "channels": 1,
        "processing_identity": {"kind": "silent_caption_test"},
        "mode": "external_final",
        "path": "audio/voice.wav",
        "cues": "audio/cues.json",
        "playback_rate": 1.0,
    }


def make_shots(job, blender, font, cues):
    call(
        blender,
        "--background",
        "--factory-startup",
        "--threads",
        "6",
        "--python-exit-code",
        "1",
        "--python",
        EXAMPLE / "scene.py",
        "--",
        job,
    )
    shots, choices = [], []
    for index, cue in enumerate(cues, start=1):
        shot_id = f"state-{index}"
        shot_dir = job / shot_id
        shot_dir.mkdir()
        svg = job / f"{shot_id}.svg"
        bar_end = 230 if index == 1 else 630
        label = "阶段一" if index == 1 else "阶段二"
        svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="480" '
            'viewBox="0 0 720 480"><rect x="36" y="36" width="648" height="84" '
            'rx="18" fill="#193846"/><line x1="90" y1="78" '
            f'x2="{bar_end}" y2="78" stroke="#58E0CB" stroke-width="26"/>'
            '<rect x="36" y="128" width="260" height="77" rx="12" fill="#193846"/>'
            '<text x="166" y="184" font-family="sans-serif" font-size="42" '
            f'text-anchor="middle" fill="#F5F4ED">{label}</text></svg>',
            encoding="utf-8",
        )
        overlay_path = shot_dir / "overlay.png"
        rasterize(svg, overlay_path, font, "#151A20", "#193846")
        position = (70, 70)
        with Image.open(job / f"plate-{index}.png") as plate:
            master = plate.convert("RGB")
        with Image.open(overlay_path) as overlay:
            overlay = overlay.resize((432, 288), Image.Resampling.LANCZOS)
            master.paste(overlay, position, overlay)
        first_path = shot_dir / "frame-001.png"
        master.save(first_path)
        start, stop = frame_at(cue["start"]), frame_at(cue["end"])
        for local in range(2, stop - start + 1):
            # Hardlink the held pose. Both shot states come from real Blender renders.
            os.link(first_path, shot_dir / f"frame-{local:03d}.png")
        shots.append(
            {
                "shot_id": shot_id,
                "story_world": "synthetic-media-fixture",
                "start_frame": start,
                "end_frame": stop,
                "source": {
                    "path": "fixture.blend",
                    "sha256": file_identity(job / "fixture.blend")["sha256"],
                },
                "dependencies": [
                    {"path": svg.name, "sha256": file_identity(svg)["sha256"]}
                ],
                "render": {
                    "blender_version": "4.4.3",
                    "engine": "CYCLES",
                    "seed": 42,
                    "samples": 4,
                    "denoise": True,
                    "display_transform": "AgX",
                    "look": "None",
                    "exposure": 0,
                    "gamma": 1,
                    "width": 1920,
                    "height": 1080,
                    "fps": 24,
                },
                "media": {
                    "role": "master",
                    "source_first_frame": 1,
                    "pattern": f"{shot_id}/frame-%03d.png",
                    "alpha": "opaque",
                    "bit_depth": 8,
                    "color_space": "display-srgb",
                },
                "handles": {"head": 0, "tail": 0},
                "facts": {
                    "kind": "explanation",
                    "label": "合成演示",
                    "evidence_ids": [EVIDENCE_ID],
                    "claim_ids": [CLAIM_ID],
                    "prohibited_implications": ["真实项目或现场"],
                },
                "receipt": f"{shot_id}/seal.json",
            }
        )
        choices.extend(
            [
                {"shot_id": shot_id, "mode": "2d", "asset": svg.name},
                {"shot_id": shot_id, "mode": "3d", "asset": "fixture.blend"},
            ]
        )
    manifest = job / "shots.json"
    atomic_json(manifest, {"schema_version": 1, "fps": 24, "shots": shots})
    seal(manifest)
    return shots, choices


def play(browser, video, *, silent=False):
    # File-origin playback exercises the actual encoded AVC/AAC streams.
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(
            executable_path=str(browser),
            args=["--autoplay-policy=no-user-gesture-required"],
        )
        version = instance.version
        page = instance.new_page()
        page.goto(video.parent.joinpath("player.html").as_uri())
        result = page.evaluate(
            """async ({name, silent}) => {
                const video = document.querySelector('video');
                const events = [];
                let updates = 0;
                video.addEventListener('timeupdate', () => updates++);
                for (const event of ['seeking', 'error']) {
                    video.addEventListener(event, () => events.push([event, video.currentTime]));
                }
                video.muted = silent;
                video.src = name;
                const finished = new Promise((resolve, reject) => {
                    video.onended = resolve;
                    video.onerror = () => reject(video.error);
                    setTimeout(() => reject(
                        `Playback timed out at ${video.currentTime} / ${video.duration}`
                    ), 45000);
                });
                await Promise.all([video.play(), finished]);
                const quality = video.getVideoPlaybackQuality();
                return {ended: video.ended, rate: video.playbackRate, muted: video.muted,
                        decodedFrames: quality.totalVideoFrames, droppedFrames: quality.droppedVideoFrames,
                        audioBytes: video.webkitAudioDecodedByteCount, events, updates};
            }""",
            {"name": video.name, "silent": silent},
        )
        instance.close()
    if (
        not result["ended"]
        or result["droppedFrames"]
        or result["muted"] != silent
        or (not silent and not result["audioBytes"])
    ):
        raise ValueError(
            f"Playback did not reach the end with every frame and audio: {result}"
        )
    return {
        **result,
        "browser": version,
        "media_sha256": file_identity(video)["sha256"],
    }


def inspect(output, job, shots, cues, ffprobe, silent):
    video = output / "video.mp4"
    probe = json.loads(
        call(
            ffprobe, "-v", "error", "-show_streams", "-of", "json", video, capture=True
        )
    )
    picture, audio = probe["streams"]
    if (
        picture["codec_name"],
        picture["width"],
        picture["height"],
        picture["r_frame_rate"],
        int(picture["nb_frames"]),
    ) != ("h264", 1920, 1080, "24/1", shots[-1]["end_frame"]) or audio[
        "codec_name"
    ] != "aac":
        raise ValueError("Unexpected stream codecs, frame count or dimensions")
    call(
        FFMPEG,
        "-v",
        "error",
        "-xerror",
        "-i",
        video,
        "-map",
        "0:v",
        "-map",
        "0:a",
        "-f",
        "null",
        "-",
    )
    if (
        file_identity(output / "voice.wav")["sha256"]
        != file_identity(job / "audio/voice.wav")["sha256"]
    ):
        raise ValueError("Delivery dry voice differs from the frozen WAV")
    subtitles = (output / "captions.srt").read_text(encoding="utf-8-sig").strip()
    if silent:
        ranges = tuple((shot["start_frame"], shot["end_frame"]) for shot in shots)
        if ranges != SILENT_RANGES:
            raise ValueError("Silent caption test boundaries changed")
        pcm = call(
            FFMPEG,
            "-v",
            "error",
            "-i",
            video,
            "-map",
            "0:a:0",
            "-f",
            "s16le",
            "-",
            capture=True,
        )
        if not pcm or np.frombuffer(pcm, dtype="<i2").any():
            raise ValueError("Expected a silent encoded audio track")

    def stamp(frame):
        seconds, milliseconds = divmod(round(frame * 1000 / 24), 1000)
        return f"00:00:{seconds:02d},{milliseconds:03d}"

    expected_srt = "\n\n".join(
        f"{number}\n{stamp(shot['start_frame'])} --> {stamp(shot['end_frame'])}\n{cue['text']}"
        for number, (shot, cue) in enumerate(zip(shots, cues, strict=True), start=1)
    )
    if subtitles != expected_srt:
        raise ValueError("SRT differs from the frame-aligned captions")

    review = output / "samples"
    review.mkdir()
    indices = [
        index
        for shot in shots
        for index in (
            shot["start_frame"],
            (shot["start_frame"] + shot["end_frame"]) // 2,
            shot["end_frame"] - 1,
        )
    ]
    selector = "+".join(f"eq(n,{index})" for index in indices)
    call(
        FFMPEG,
        "-v",
        "error",
        "-i",
        video,
        "-vf",
        f"select='{selector}'",
        "-fps_mode",
        "vfr",
        review / "%02d.png",
    )
    metrics = []
    for number, index in enumerate(indices, 1):
        shot = next(
            shot for shot in shots if shot["start_frame"] <= index < shot["end_frame"]
        )
        with Image.open(review / f"{number:02d}.png") as image:
            actual = np.asarray(image.convert("RGB"), dtype=np.int16)
        with Image.open(job / shot["shot_id"] / "frame-001.png") as image:
            master = np.asarray(image.convert("RGB"), dtype=np.int16)
        # Allow AVC rounding while independently checking the 2D strip and 3D plate.
        errors = {
            "overlay_mae": float(
                np.abs(actual[70:200, :520] - master[70:200, :520]).mean()
            ),
            "plate_mae": float(
                np.abs(actual[250:900, 500:1500] - master[250:900, 500:1500]).mean()
            ),
        }
        rail = actual[904:]
        bright = int(
            (
                (rail[:, :, 0] > 210) & (rail[:, :, 1] > 210) & (rail[:, :, 2] > 210)
            ).sum()
        )
        if max(errors.values()) > 8 or bright < 100:
            raise ValueError(
                f"Frame {index} failed the source or visible caption check: {errors}, {bright}"
            )
        metrics.append({"frame": index, **errors, "bright_rail_pixels": bright})
    return metrics


def add_bookends(job, project, runtime, *, fixed):
    """Generate local fixture assets for the authorized B-voice reproduction."""
    rate = 48000
    time = np.arange(10 * rate) / rate
    tone = 0.2 * np.sin(2 * np.pi * 330 * time)
    score = job / "synthetic-bookend-score.wav"
    soundfile.write(score, np.column_stack((tone, tone)), rate)
    settings = read_json(runtime)
    settings["idc_bookend_music"] = {
        "path": score.name,
        "sha256": file_identity(score)["sha256"],
        "attribution": "Generated sine tone",
        "rights": "Synthetic fixture",
    }
    project["idc_bookends"] = {}
    pictures = {}
    for name, color in (("opening", "navy"), ("closing", "purple")):
        frame_count = BOOKEND_FRAMES[name]
        picture = job / f"{name}.mp4"
        call(
            FFMPEG,
            "-nostdin",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color={color}:s=1920x1080:r=24",
            "-frames:v",
            frame_count,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            picture,
        )
        pictures[name] = {
            "path": picture.name,
            "sha256": file_identity(picture)["sha256"],
            "frames": frame_count,
        }
        project["idc_bookends"][name] = {
            "source_start": 0,
            "fade_in_seconds": 0.5,
            "fade_out_seconds": 0.5,
            "gain_db": 0,
        }
        if not fixed:
            project["idc_bookends"][name].update(pictures[name])
    if fixed:
        policy = job / "synthetic-bookend-pictures.json"
        atomic_json(
            policy,
            {
                "schema_version": 1,
                "asset_id": "synthetic-main-fixture",
                "pictures": pictures,
            },
        )
        settings["idc_bookend_picture_policy"] = policy.name
    atomic_json(runtime, settings)


def run(args):
    baseline = resolve_baseline()
    default_voice = baseline.document["voice"]["id"]
    if default_voice != "b-male-v1":
        raise ValueError("The active baseline must default to B voice")
    job = args.job.resolve()
    if args.voice_review:
        if args.silent:
            raise ValueError("--voice-review requires --runtime")
        if (
            not (job / "narration.json").is_file()
            or not (job / "episode.json").is_file()
        ):
            raise ValueError("--voice-review requires an existing B-voice fixture job")
    else:
        job.mkdir(parents=True, exist_ok=False)
    runtime = job / "runtime.json"
    runtime_config = {
        "font": str(args.font),
        "ffprobe": str(args.ffprobe),
        "remotion_install": str(args.remotion),
    }
    if args.showreel_scripts:
        ffmpeg = args.ffprobe.with_name("ffmpeg" + args.ffprobe.suffix)
        runtime_config.update(
            motion_showreel_renderer=str(args.showreel_scripts / "render.mjs"),
            motion_showreel_dependencies=str(args.showreel_scripts),
            motion_showreel_browser=str(args.browser),
            motion_showreel_ffmpeg=str(ffmpeg),
        )
    os.environ["NEWS_TO_VIDEO_BROWSER"] = str(args.browser)
    scenes = [{"segments": SILENT_SEGMENTS if args.silent else SEGMENTS}]
    if not args.voice_review:
        atomic_json(runtime, runtime_config)
        prepare_editorial(job, scenes[0]["segments"])
    item = read_json(job / "package.json")["news"][0]
    sources = [
        {"id": EVIDENCE_ID, "url": item["evidence"][0]["url"], "title": item["title"]}
    ]
    if args.silent:
        cues, voice = prepare_silent_audio(job)
    else:
        narration = job / "narration.json"
        if args.voice_review:
            scenes = read_json(narration)["scenes"]
            review_args = ["--voice-review", args.voice_review]
        else:
            atomic_json(narration, {"title": "制作流程复现", "scenes": scenes})
            review_args = []
        script(
            "production",
            "new",
            "--episode",
            job / "episode.json",
            "--project",
            narration,
            "--runtime",
            args.runtime,
            "--freeze",
            *review_args,
        )
        if not args.voice_review:
            print(
                "Review audio/candidate/voice.wav at 1× and complete "
                "audio/candidate/continuity-review.json. "
                "Resume with --voice-review and the same --job."
            )
            return
        cues = read_json(job / "audio/cues.json")
        voice = read_json(job / "audio/voice-config.json")
        if voice["processing_identity"]["voice_id"] != default_voice:
            raise ValueError(f"Frozen audio does not use {default_voice}")
    shots, choices = make_shots(job, args.blender, args.font, cues)
    preview_project = job / "preview-project.json"
    project = {
        "title": "公开制作复现",
        "episode_id": EPISODE_ID,
        "narrative_version": 1,
        "narrative_manifest": "shots.json",
        "production_mode": "daily_editorial",
        "voice": voice,
        "music": {"mode": "off"},
        "sources": sources,
        "scenes": scenes,
    }
    atomic_json(preview_project, project)
    if not args.showreel_scripts:
        script("check_runtime", "--runtime", runtime, "--project", preview_project)
    engine_args = (
        ["--visual-engine", "motion_showreel"] if args.showreel_scripts else []
    )
    preview = job / ("delivery" if args.silent else "preview")
    script(
        "render",
        preview_project,
        "--backend-only",
        "--output",
        preview,
        "--runtime",
        runtime,
        *engine_args,
    )
    preview_metrics = inspect(preview, job, shots, cues, args.ffprobe, args.silent)
    (preview / "player.html").write_text("<video></video>", encoding="utf-8")
    video = preview / "video.mp4"
    playback = play(args.browser, video, silent=args.silent)
    atomic_json(preview / "playback.json", playback)
    wave = file_identity(job / "audio/voice.wav")
    if args.silent:
        atomic_json(
            job / "reproduction.json",
            {
                "commit": call("git", "-C", REPO, "rev-parse", "HEAD", capture=True)
                .decode()
                .strip(),
                "baseline": baseline.identity(),
                "default_voice": default_voice,
                "fixture_voice": None,
                "mode": "silent_caption_test",
                "visual_engine": read_json(preview / "validation.json")[
                    "visual_engine"
                ],
                "frames": shots[-1]["end_frame"],
                "cues": len(cues),
                "full_decode": True,
                "frame_metrics": preview_metrics,
                "playback": playback,
            },
        )
        return

    motion = read_json(preview / "motion-report.json")
    atomic_json(
        job / "animatic-review.json",
        {
            "schema_version": 1,
            "kind": "animatic_review",
            "episode_id": EPISODE_ID,
            "baseline_id": baseline.document["version"],
            "baseline": file_identity(baseline.path),
            "scope": {
                "semantic_goal": "Two mixed states timed to the frozen narration.",
                "scenes": [0],
                "evidence_ids": [EVIDENCE_ID],
            },
            "visual_path": "narrative_v1",
            "consumer": motion["consumer"],
            "preview": file_identity(video),
            "project": file_identity(preview_project),
            "motion_report": file_identity(preview / "motion-report.json"),
            "validation": file_identity(preview / "validation.json"),
            "playback": file_identity(preview / "playback.json"),
            "checks": {name: True for name in ANIMATIC_CHECKS},
            "voice_window": {
                "source": wave,
                "window": wave,
                "start_sample": 0,
                "end_sample": voice["samples"],
            },
            "observations": [
                {
                    "shot_id": shot["shot_id"],
                    "observed": "Encoded 3D plate with an SVG state strip.",
                    "evidence": str(preview / "samples"),
                }
                for shot in shots
            ],
            "limitations": [
                "Programmatic video playback and frame inspection.",
                "Human listening, mobile and editorial acceptance were not run.",
            ],
        },
    )
    project.update(
        visual_refinement={
            "shots": choices,
            "director_review": {
                "schema_version": 1,
                "kind": "source_only",
                "evidence_ids": [EVIDENCE_ID],
                "reason": (
                    "The fixture verifies caption timing and compositing. Its source "
                    "only provides those test conditions and supplies no equipment "
                    "operation or engineering relationship to demonstrate."
                ),
            },
        },
        animatic_review_receipt="animatic-review.json",
    )
    if baseline.document.get("idc_bookends"):
        add_bookends(
            job,
            project,
            runtime,
            fixed=baseline.document.get("idc_bookend_visuals") == "sealed_assets",
        )
    project_path = job / "project.json"
    atomic_json(project_path, project)
    output = job / "delivery"
    script(
        "production",
        "new",
        "--episode",
        job / "episode.json",
        "--project",
        project_path,
        "--output",
        output,
        "--runtime",
        runtime,
    )
    body_output = output / "body" if baseline.document.get("idc_bookends") else output
    final_metrics = inspect(body_output, job, shots, cues, args.ffprobe, silent=False)
    receipt = read_json(output / "production-receipt.json")
    if (
        receipt["production_track"] != "main"
        or receipt["baseline"] != baseline.identity()
        or receipt["selected_voice"] != default_voice
    ):
        raise ValueError(
            "Delivery differs from the active main baseline or requested voice"
        )
    atomic_json(
        job / "reproduction.json",
        {
            "commit": call("git", "-C", REPO, "rev-parse", "HEAD", capture=True)
            .decode()
            .strip(),
            "platform": platform.platform(),
            "python": platform.python_version(),
            "node": call("node", "--version", capture=True).decode().strip(),
            "blender": "4.4.3 / Cycles CPU",
            "browser": playback["browser"],
            "ffmpeg": call(FFMPEG, "-version", capture=True).decode().splitlines()[0],
            "ffprobe": call(args.ffprobe, "-version", capture=True)
            .decode()
            .splitlines()[0],
            "font": {
                "name": args.font.name,
                "sha256": file_identity(args.font)["sha256"],
            },
            "baseline": receipt["baseline"],
            "default_voice": default_voice,
            "fixture_voice": receipt["selected_voice"],
            "frames": receipt["inputs"]["frame_count"],
            "cues": receipt["inputs"]["cue_count"],
            "frozen_audio_sha256": wave["sha256"],
            "full_decode": True,
            "preview_frame_metrics": preview_metrics,
            "delivery_frame_metrics": final_metrics,
            "playback": playback,
            "production_receipt": file_identity(output / "production-receipt.json"),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--runtime", type=lambda value: Path(value).resolve())
    mode.add_argument(
        "--silent", action="store_true", help="Run the public caption test"
    )
    parser.add_argument(
        "--voice-review",
        type=lambda value: Path(value).resolve(),
        help="Resume the B-voice fixture with a completed continuity review",
    )
    for argument in ("job", "blender", "font", "ffprobe", "remotion", "browser"):
        parser.add_argument(
            f"--{argument}", required=True, type=lambda value: Path(value).resolve()
        )
    parser.add_argument("--showreel-scripts", type=lambda value: Path(value).resolve())
    run(parser.parse_args())
