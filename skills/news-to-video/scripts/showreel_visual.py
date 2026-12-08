"""Render sealed narrative masters with motion-showreel's deterministic page runner."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from joint_directing import stage_directing
from narrative_media import stage_manifest


ENGINE = "motion_showreel"
STAGE = Path(__file__).with_name("showreel_stage.html")


def preflight(project, runtime):
    if project.get("narrative_version") != 1:
        raise ValueError("motion-showreel requires a sealed narrative_v1 master")
    if project.get("editorial", {}).get("component_dir"):
        raise ValueError(
            "React scene sources must be rendered and sealed before motion-showreel composition"
        )
    renderer = Path(runtime["motion_showreel_renderer"]).resolve(strict=True)
    dependencies = Path(runtime["motion_showreel_dependencies"]).resolve(strict=True)
    browser = Path(runtime["motion_showreel_browser"]).resolve(strict=True)
    ffmpeg = Path(runtime["motion_showreel_ffmpeg"]).resolve(strict=True)
    probe = Path(runtime["ffprobe"]).resolve(strict=True)
    if (
        ffmpeg.parent != probe.parent
        or ffmpeg.stem != "ffmpeg"
        or probe.stem != "ffprobe"
    ):
        raise ValueError(
            "Configure motion-showreel's ffmpeg and ffprobe in the same tools directory"
        )
    if not shutil.which("node"):
        raise ValueError("motion-showreel requires Node on PATH")
    return dependencies, (renderer, browser, ffmpeg), probe, 1920, 1080, 24


def stage(project, cues, duration, base, folder, font):
    folder.mkdir(parents=True, exist_ok=True)
    frames = round(duration * project["fps"])
    shots = stage_manifest(project, base, folder, frames)
    font_asset = f"font{font.suffix}"
    shutil.copyfile(font, folder / font_asset)
    shutil.copyfile(STAGE, folder / "index.html")
    overlay = STAGE.with_name("showreel_overlay.mjs")
    shutil.copyfile(overlay, folder / overlay.name)
    payload = {
        "font": font_asset,
        "fps": project["fps"],
        "frames": frames,
        "narrative_shots": shots,
        "directing": stage_directing(project, base, folder, frames),
        "cues": cues if project["editorial"]["captions"] == "bottom_rail" else [],
        "scenes": [
            {"kind": "narrative", "image_fit": "sealed source", "shots": []}
            for _scene in project["scenes"]
        ],
    }
    (folder / "timing.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )
    return payload


def render_key(folder, payload, runtime):
    renderer, browser, ffmpeg = runtime
    # Staging already verified the bytes against the sealed master; the key binds the exact selected shots.
    digests = [shot["master_identity"] for shot in payload["narrative_shots"]]
    timing = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    paths = (
        folder / "index.html",
        folder / "showreel_overlay.mjs",
        folder / payload["font"],
        renderer,
        browser,
        ffmpeg,
    )
    if payload["directing"]:
        paths += tuple(
            folder / overlay["reference"]["asset"]
            for overlay in payload["directing"]["overlays"]
            if overlay.get("reference")
        )
    for path in paths:
        with path.open("rb") as stream:
            digests.append(hashlib.file_digest(stream, "sha256").hexdigest())
    for name in ("browser.mjs", "text-hook.mjs"):
        path = renderer.parent / "lib" / name
        digests.append(hashlib.sha256(path.read_bytes()).hexdigest())
    return hashlib.sha256(
        json.dumps([timing, digests], sort_keys=True).encode()
    ).hexdigest()


def render(dependencies, runtime, folder, silent, payload, log):
    renderer, browser, ffmpeg = runtime
    environment = {
        **os.environ,
        "CHROME_PATH": str(browser),
        "PATH": os.pathsep.join((str(ffmpeg.parent), os.environ.get("PATH", ""))),
    }
    with log.open("w", encoding="utf-8") as report:
        command = [
            "node",
            str(renderer),
            str(folder),
            "--size",
            "1920x1080",
            "--fps",
            str(payload["fps"]),
            "--workers",
            "3",
            "--png",
            "--crf",
            "16",
            "--out",
            str(silent),
        ]
        subprocess.run(
            command,
            cwd=dependencies,
            env=environment,
            stdout=report,
            stderr=subprocess.STDOUT,
            check=True,
        )
