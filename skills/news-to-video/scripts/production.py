"""Make new news programmes or revalidate existing deliveries with one baseline."""

import argparse
from contextlib import nullcontext
from datetime import date
import hashlib
import json
import os
from pathlib import Path
from shutil import copyfile
import re
import subprocess
import sys

import idc_bookends
import idc_inline_tail

from episode import atomic_json, file_identity, read_json, verify_identity
from media_storage import (
    job_guard,
    managed_job,
    render_storage,
    stage_storage,
    start_job,
)
from production_contract import (
    read_editorial,
    require_caption_text,
    resolve_baseline,
    verify_delivery_inputs,
)

RUNTIME = Path.home() / ".cache/news-to-video/runtime.json"
PRODUCTION_TRACK = "main"


def locked_script(editorial, project):
    """Only new jobs must be identical to the locally locked programme draft."""
    state = editorial.episode
    stage = state.get("stage_receipts", {}).get("editorial_locked")
    identity = state.get("draft")
    if not stage or not identity or state.get("delivery_receipts"):
        raise ValueError(
            "New production needs an editorial lock and an undelivered episode"
        )
    verify_identity(identity)
    draft = read_json(identity["path"])
    if draft["episode_id"] != state["episode_id"]:
        raise ValueError("Locked draft belongs to a different episode")
    segments = [item for scene in project["scenes"] for item in scene["segments"]]
    for field in ("text", "spoken"):

        def words(units):
            text = "".join(unit.get(field, unit["text"]) for unit in units)
            return "".join(re.findall(r"\w", text))

        if words(draft["paragraphs"]) != words(segments):
            raise ValueError(
                f"Production {field} differs from the locked editorial draft"
            )
    return identity


def freeze_narration(
    project,
    project_path,
    baseline,
    runtime_path,
    *,
    voice_review=None,
    reviewed_groups=(),
):
    """Synthesize dry narration and measure cues for the formal production pass.

    Visual review can use estimated timings. Reuse an existing frozen master
    through external_final when preparing the technical preview and final cut.
    """
    from render import prepare_narration
    from voice_review import pending_review, require_review
    import soundfile

    audio = project_path.parent / "audio"
    if (audio / "freeze-receipt.json").exists():
        raise ValueError("Audio already frozen; use the existing receipt or a new job")
    voice = baseline.document["voice"]
    narration = {
        "title": project["title"],
        "scenes": project["scenes"],
        "voice": {"id": voice["id"], "speed": voice["generation_speed"]},
    }
    require_caption_text(narration["scenes"], baseline)
    # Ignore visual changes while binding the caption text, order, and spoken words.
    content = {
        "voice": narration["voice"],
        "captions": [
            [
                [segment["text"], segment.get("spoken", segment["text"])]
                for segment in scene["segments"]
            ]
            for scene in narration["scenes"]
        ],
    }
    content_sha256 = hashlib.sha256(
        json.dumps(content, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    if voice_review is None:
        group_ids = [file_identity(path) for path in reviewed_groups]
        locator = hashlib.sha256(
            json.dumps(group_ids, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        candidate = audio / (f"candidate-{locator}" if group_ids else "candidate")
        cache = audio / "cache"
        cache.mkdir(parents=True, exist_ok=True)
        candidate.mkdir(exist_ok=True)
        candidate_wave = candidate / "voice.wav"
        candidate_cues = candidate / "cues.json"
        manifest_path = candidate / "narration.json"
        review_path = candidate / "continuity-review.json"
        if manifest_path.exists():
            manifest = read_json(manifest_path)
            if manifest["content_sha256"] != content_sha256:
                raise ValueError(
                    "Existing B candidate belongs to a different locked script"
                )
            verify_identity(manifest["wave"])
            verify_identity(manifest["cues"])
        else:
            _, _, _, cues, _, processing = prepare_narration(
                narration,
                read_json(runtime_path),
                cache,
                project_path.parent,
                candidate,
                24,
                reviewed_groups,
            )
            atomic_json(candidate_cues, cues)
            atomic_json(review_path, pending_review(candidate_wave, candidate_cues))
            atomic_json(
                manifest_path,
                {
                    "content_sha256": content_sha256,
                    "wave": file_identity(candidate_wave),
                    "cues": file_identity(candidate_cues),
                    "processing_identity": processing,
                },
            )
        return {
            "status": "pending_voice_review",
            "wave": str(candidate_wave),
            "cues": str(candidate_cues),
            "voice_review": str(review_path),
        }
    if reviewed_groups:
        raise ValueError("Prepare a new audition before confirming replacement groups")
    voice_review = Path(voice_review).resolve()
    candidate = voice_review.parent
    if candidate.parent != audio.resolve() or not re.fullmatch(
        r"candidate(?:-[0-9a-f]{16})?", candidate.name
    ):
        raise ValueError("Voice review must be in the prepared job candidate directory")
    manifest = read_json(candidate / "narration.json")
    if manifest["content_sha256"] != content_sha256:
        raise ValueError("Voice review belongs to a different locked script")
    candidate_wave = candidate / "voice.wav"
    candidate_cues = candidate / "cues.json"
    for key, path in (("wave", candidate_wave), ("cues", candidate_cues)):
        if manifest[key] != file_identity(path):
            raise ValueError(f"Prepared B candidate {key} changed")
    continuity = require_review(voice_review, candidate_wave, candidate_cues)
    processing = manifest["processing_identity"]
    if (processing["voice_id"], processing["backend"]) != (
        voice["id"],
        voice["backend"],
    ):
        raise ValueError("Generated voice identity differs from the selected baseline")
    wave = audio / "voice.wav"
    copyfile(candidate_wave, wave)
    copyfile(candidate_cues, audio / "cues.json")
    if file_identity(wave)["sha256"] != manifest["wave"]["sha256"]:
        raise ValueError("B candidate waveform changed during freeze")
    if file_identity(audio / "cues.json")["sha256"] != manifest["cues"]["sha256"]:
        raise ValueError("B candidate cues changed during freeze")
    info = soundfile.info(wave)
    receipt = {
        "sha256": file_identity(wave)["sha256"],
        "sample_rate": info.samplerate,
        "samples": info.frames,
        "channels": info.channels,
        "processing_identity": processing,
        "cue_count": len(read_json(candidate_cues)),
    }
    atomic_json(
        audio / "voice-config.json",
        {
            **{key: value for key, value in receipt.items() if key != "cue_count"},
            "mode": "external_final",
            "path": "audio/voice.wav",
            "cues": "audio/cues.json",
            "playback_rate": 1.0,
        },
    )
    result = {**receipt, "continuity_review": continuity}
    atomic_json(audio / "freeze-receipt.json", result)
    return result


def input_paths(document):
    """Collect resolved identities that an upcoming render has already verified."""
    if isinstance(document, dict):
        if "path" in document and "sha256" in document:
            yield Path(document["path"])
        for value in document.values():
            yield from input_paths(value)
    elif isinstance(document, list):
        for value in document:
            yield from input_paths(value)


def compose(args, editorial, baseline):
    """Render once into an isolated output and identify the actual consumed artifacts."""
    import render

    binding = editorial.binding()
    source = None
    if args.mode == "revalidate":
        deliveries = editorial.episode.get("delivery_receipts", [])
        if not deliveries:
            raise ValueError("Revalidation requires a previously delivered episode")
        source = deliveries[-1]["artifact"]
        verify_identity(source)
        if Path(source["path"]).resolve() == (args.output / "video.mp4").resolve():
            raise ValueError("Revalidation needs a new output path")
    project = read_json(args.project)
    if args.mode == "new":
        binding["draft"] = locked_script(editorial, project)
    plan_date = editorial.plan["publish_date"]
    headline = args.publish_title or editorial.plan["headline"]
    if not headline.strip() or len(headline.splitlines()) != 1:
        raise ValueError("The publication title must be one nonblank line")
    delivery_copy = {
        "headline": headline.strip(),
        "interaction": editorial.plan["interaction"],
    }

    def prepare_bookends(document):
        historical = args.mode == "revalidate" and date.fromisoformat(plan_date) < date(
            2026, 12, 2
        )
        if (
            baseline.document.get("idc_bookend_visuals") == "sealed_assets"
            and any(package["domain"] == "idc" for package in editorial.packages)
            and not historical
            and document.get("date_label") != plan_date
        ):
            raise ValueError(
                "The IDC project date must match the registered editorial plan"
            )
        return idc_bookends.prepare(
            document,
            args.project.parent,
            editorial.packages,
            baseline,
            args.runtime,
            historical=historical,
        )

    bookends = prepare_bookends(project)
    inputs = verify_delivery_inputs(
        project, args.project, editorial, baseline, new=args.mode == "new"
    )
    inline_tail = idc_inline_tail.prepare(
        project, args.project.parent, editorial.packages, baseline, args.runtime
    )
    render_output = args.output / "body" if bookends or inline_tail else args.output
    options = render.argument_parser().parse_args(
        [
            str(args.project),
            "--output",
            str(render_output),
            "--runtime",
            str(args.runtime),
            "--visual-engine",
            baseline.document.get("composition_engine", render.ENGINE),
        ]
    )
    keep = [args.episode, *input_paths(binding), *input_paths(inputs)]
    if source:
        keep.append(Path(source["path"]))
    if bookends:
        keep.extend(input_paths(bookends.inputs()))
    if inline_tail:
        keep.extend(input_paths(inline_tail))
    job = managed_job(args.output)
    if args.mode == "new" and job:
        start_job(job, keep=keep)
    with render_storage(
        args.project, args.output, args.min_free_bytes, keep=keep
    ) as job:
        # A complete output is immutable. An interrupted render may resume with the same inputs.
        receipt_path = args.output / "production-receipt.json"
        if receipt_path.exists():
            raise ValueError("The output path already contains a production delivery")
        pending = args.output / "production-inputs.json"
        expected = {
            **binding,
            "inputs": inputs,
            "baseline": baseline.identity(),
            "selected_voice": baseline.document["voice"]["id"],
            "delivery_copy": delivery_copy,
        }
        if bookends:
            expected["idc_bookends"] = bookends.inputs()
        if inline_tail:
            expected["idc_inline_tail"] = inline_tail
        if pending.exists():
            if read_json(pending) != expected:
                raise ValueError(
                    "Interrupted output belongs to different production inputs"
                )
        else:
            if any(
                (args.output / name).exists()
                for name in ("video.mp4", "project.json", "validation.json")
            ):
                raise ValueError(
                    "Existing media requires a fresh production output path"
                )
            atomic_json(pending, expected)
        render.run(
            options,
            reclaim_narrative_stage=job is not None,
            production_context=baseline.identity(),
            visual_review=inputs.get("visual_review"),
        )
        if read_editorial(args.episode).binding() != editorial.binding():
            raise ValueError("Editorial bindings changed while rendering")
        verified = verify_delivery_inputs(
            read_json(args.project),
            args.project,
            editorial,
            baseline,
            new=args.mode == "new",
        )
        if verified != inputs:
            raise ValueError("Production inputs changed while rendering")
        current = resolve_baseline(args.baseline, args.baseline_sha256)
        if current.identity() != baseline.identity():
            raise ValueError("Effective baseline changed while rendering")
        validation = read_json(render_output / "validation.json")
        frozen = validation.get("frozen_audio") or {}
        rail = validation[options.visual_engine]
        if (
            validation.get("production_baseline") != baseline.identity()
            or validation.get("visual_refinement") != inputs.get("visual_review")
            or not validation["full_decode_passed"]
            or validation["visual_engine"] != options.visual_engine
            or frozen.get("sha256") != inputs["frozen_audio"]["sha256"]
            or frozen.get("cue_sha256") != inputs["cues"]["sha256"]
            or frozen.get("tts_invoked") is not False
            or frozen.get("playback_rate") != 1.0
            or validation["cue_count"] != inputs["cue_count"]
            or not validation["continuous_captions"]
            or rail["captions_in_video"] != baseline.document["captions"]["consumer"]
            or rail["picture_frame_count"] != inputs["frame_count"]
        ):
            raise ValueError("Composition receipt differs from actual baseline inputs")
        if bookends:
            packaged = idc_bookends.compose(
                bookends, render_output, args.output, validation
            )
            if bookends != prepare_bookends(read_json(args.project)):
                raise ValueError("IDC bookend inputs changed during composition")
            for name in ("voice.wav", "motion-report.json"):
                copyfile(render_output / name, args.output / name)
            validation["duration"] = packaged["frame_count"] / validation["fps"]
            validation["encoded_metadata"]["duration"] = validation["duration"]
            validation[options.visual_engine]["picture_frame_count"] = packaged[
                "frame_count"
            ]
            validation["idc_bookends"] = packaged
            validation["artifacts"].update(
                {
                    name: file_identity(args.output / name)
                    for name in validation["artifacts"]
                }
            )
            atomic_json(args.output / "validation.json", validation)
        elif "idc_editorial" in inputs:
            validation["idc_editorial"] = inputs["idc_editorial"]
            if inline_tail:
                tail = idc_inline_tail.compose(
                    inline_tail, render_output, args.output, validation
                )
                if inline_tail != idc_inline_tail.prepare(
                    read_json(args.project), args.project.parent, editorial.packages,
                    baseline, args.runtime,
                ):
                    raise ValueError("IDC centered-tail inputs changed during composition")
                validation["idc_inline_tail"] = {"inputs": inline_tail, **tail}
                validation["duration"] = tail["frame_count"] / validation["fps"]
                validation["encoded_metadata"]["duration"] = validation["duration"]
                rail["picture_frame_count"] = tail["frame_count"]
                validation["artifacts"] = {
                    name: file_identity(args.output / name)
                    for name in validation["artifacts"]
                }
            atomic_json(args.output / "validation.json", validation)
        artifacts = {
            name: file_identity(args.output / name)
            for name in (
                "video.mp4",
                "captions.srt",
                "voice.wav",
                "timeline.json",
                "validation.json",
            )
        }
        if artifacts["voice.wav"]["sha256"] != frozen["sha256"]:
            raise ValueError("Delivered voice bytes differ from the frozen input")
        if source and artifacts["video.mp4"]["sha256"] == source["sha256"]:
            raise ValueError("Revalidation reproduced the old delivery byte for byte")
        receipt = {
            "schema_version": 1,
            "kind": "production_delivery",
            "production_track": PRODUCTION_TRACK,
            "mode": args.mode,
            **expected,
            "artifacts": artifacts,
            "previous_delivery": source,
        }
        packaged = validation.get("idc_bookends") if bookends else None
        if (
            (args.mode == "new" or args.update_mixer)
            and packaged
            and packaged.get("score_rotation")
        ):
            runtime = read_json(args.runtime) if args.runtime.is_file() else {}
            mixer_path = runtime.get("music_mixer_asset")
            if mixer_path is not None:
                if (
                    not isinstance(mixer_path, str)
                    or Path(mixer_path).name != "music-mixer.html"
                ):
                    raise ValueError(
                        "music_mixer_asset must name a music-mixer.html file"
                    )
                from music_mixer import publish_idc_preview

                receipt["music_mixer_asset"] = publish_idc_preview(
                    args.runtime.parent / mixer_path,
                    packaged,
                    args.output / "voice.wav",
                    delivery_copy["headline"],
                )
        atomic_json(receipt_path, receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    opening = modes.add_parser(
        "start", help="Prepare today's managed job and retire expired jobs"
    )
    opening.add_argument("--job", required=True, type=Path)
    for mode in ("probe", "new", "revalidate"):
        command = modes.add_parser(mode)
        command.set_defaults(
            baseline=None, baseline_sha256=None, publish_title=None, update_mixer=False
        )
        command.add_argument("--episode", type=Path, required=True)
        if mode == "probe":
            continue
        command.add_argument("--project", type=Path, required=True)
        command.add_argument("--output", type=Path)
        command.add_argument(
            "--runtime",
            type=Path,
            default=Path(os.environ.get("NEWS_TO_VIDEO_RUNTIME", RUNTIME)),
        )
        command.add_argument("--min-free-bytes", type=int)
        command.add_argument("--freeze", action="store_true")
        command.add_argument("--voice-review", type=Path)
        command.add_argument(
            "--voice-group-review", type=Path, action="append", default=[]
        )
        if mode == "revalidate":
            command.add_argument("--baseline", type=Path)
            command.add_argument("--baseline-sha256")
            command.add_argument(
                "--publish-title", help="Approved title for this revision"
            )
            command.add_argument("--update-mixer", action="store_true")
    args = parser.parse_args()
    try:
        if args.mode == "start":
            job = args.job.absolute()
            if managed_job(job) != job or job.resolve() != job:
                raise ValueError(
                    "Use a resolved jobs/YYYY-MM-DD/<episode-id> directory"
                )
            result = start_job(job)
            job.mkdir(parents=True, exist_ok=True)
            print(json.dumps(result, ensure_ascii=True), flush=True)
            return 0
        if (args.baseline is None) != (args.baseline_sha256 is None):
            raise ValueError("Candidate baseline and SHA-256 must be supplied together")
        baseline = resolve_baseline(args.baseline, args.baseline_sha256)
        editorial = read_editorial(args.episode.resolve())
        if args.mode == "probe":
            result = {
                "production_track": PRODUCTION_TRACK,
                **baseline.identity(),
                "composition_engine": baseline.document.get(
                    "composition_engine", "remotion_editorial"
                ),
                "episode_id": editorial.episode["episode_id"],
                **editorial.binding(),
            }
        else:
            args.project = args.project.resolve()
            if args.output is not None:
                args.output = args.output.resolve()
            if (args.voice_review or args.voice_group_review) and not args.freeze:
                raise ValueError("Voice review options require --freeze")
            if args.freeze:
                project = read_json(args.project)
                if args.mode == "new":
                    locked_script(editorial, project)
                audio_job = managed_job(args.project)
                if args.mode == "new" and audio_job:
                    start_job(
                        audio_job,
                        keep=(args.episode, *input_paths(editorial.binding())),
                    )
                with job_guard(audio_job) if audio_job else nullcontext():
                    storage = (
                        stage_storage(
                            audio_job, args.min_free_bytes, "Narration freeze"
                        )
                        if audio_job
                        else nullcontext()
                    )
                    with storage:
                        result = freeze_narration(
                            project,
                            args.project,
                            baseline,
                            args.runtime,
                            voice_review=args.voice_review,
                            reviewed_groups=args.voice_group_review,
                        )
            else:
                if args.output is None:
                    raise ValueError("Composition requires --output")
                result = compose(args, editorial, baseline)
        print(json.dumps(result, ensure_ascii=True), flush=True)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
