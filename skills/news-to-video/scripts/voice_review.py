"""Produce a B-voice continuity candidate and bind listening to measured narration."""

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf

from episode import atomic_json, file_identity, read_json, verify_identity
from voice_backend import make_voice


def selected_segments(project, scene, first, last):
    """Return an inclusive range from a single scene, in locked script order."""
    if (
        any(type(index) is not int for index in (scene, first, last))
        or not 0 <= scene < len(project["scenes"])
        or not 0 <= first < last < len(project["scenes"][scene]["segments"])
    ):
        raise ValueError(
            "B continuity group needs at least two consecutive captions in one scene"
        )
    return project["scenes"][scene]["segments"][first : last + 1]


def words(segments):
    return [segment.get("spoken", segment["text"]) for segment in segments]


def propose_group(project, runtime, output, scene, first, last, voice):
    """Generate a continuous read with the same pinned B reference and processing."""
    segments = selected_segments(project, scene, first, last)
    spoken = words(segments)
    output.mkdir(parents=True, exist_ok=True)
    report = output / "group-review.json"
    if report.exists() or (output / "continuous.wav").exists():
        raise ValueError("Use a new output directory for a new B continuity candidate")
    cache = output / "cache"
    cache.mkdir(exist_ok=True)
    grouped = {"scenes": [{"segments": [{"text": "".join(spoken)}]}], "voice": voice}
    items, processing = make_voice(grouped, runtime, cache)
    audio = items[0]
    candidate = output / "continuous.wav"
    sf.write(candidate, audio["audio"], audio["sr"], subtype="PCM_16")
    atomic_json(
        report,
        {
            "schema_version": 1,
            "scene": scene,
            "first": first,
            "last": last,
            "spoken": spoken,
            "wave": file_identity(candidate),
            "processing_identity": processing,
            "review": {
                "listening": "pending",
                "wording_and_timing": "pending",
                "note": "",
            },
            "cues": [],
        },
    )
    return report


def load_group(path, project, processing):
    """Load a reviewed waveform and exact caption sample ranges before master assembly."""
    item = read_json(path)
    scene, first, last = (item[key] for key in ("scene", "first", "last"))
    segments = selected_segments(project, scene, first, last)
    if (
        item.get("schema_version") != 1
        or item["spoken"] != words(segments)
        or item["processing_identity"] != processing
    ):
        raise ValueError(
            "B continuity group differs from the locked wording or voice settings"
        )
    review = item.get("review", {})
    if (
        review.get("listening") != "same_voice"
        or review.get("wording_and_timing") != "verified"
        or not has_text(review.get("note"))
    ):
        raise ValueError(
            "Review the group at 1x and verify the exact wording and cue boundaries"
        )
    verify_identity(item["wave"])
    waveform, sample_rate = sf.read(item["wave"]["path"], dtype="float32")
    if (
        waveform.ndim != 1
        or sample_rate != 24000
        or not len(waveform)
        or not np.isfinite(waveform).all()
        or np.max(np.abs(waveform)) >= 1
    ):
        raise ValueError(
            "B continuity group needs the original mono 24 kHz dry candidate"
        )
    cues = item["cues"]
    if len(cues) != len(segments):
        raise ValueError("B continuity group needs one measured cue per locked caption")
    measured = []
    previous_end = 0
    for cue, segment in zip(cues, segments):
        start, stop = (cue[key] for key in ("start_sample", "speech_end_sample"))
        if (
            type(start) is not int
            or type(stop) is not int
            or not previous_end <= start < stop <= len(waveform)
            or stop - start < 1000
        ):
            raise ValueError(
                "B group cue samples must be positive, ordered and inside the wave"
            )
        measured.append(
            {"text": segment["text"], "start_sample": start, "speech_end_sample": stop}
        )
        previous_end = stop
    return (
        (scene, first, last),
        {"scene": scene, "audio": waveform, "sr": sample_rate, "group_cues": measured},
    )


def pending_review(candidate, cues):
    """Prepare a worksheet for one continuous, original-speed dry audition."""
    return {
        "schema_version": 1,
        "wave": file_identity(candidate),
        "cues": file_identity(cues),
        "listening": "pending",
        "reviewer": "",
        "note": "",
    }


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def require_review(path, wave, cues):
    """Require a finished audition for these exact dry audio and cue bytes."""
    review = read_json(path)
    if (
        review.get("schema_version") != 1
        or review.get("wave") != file_identity(wave)
        or review.get("cues") != file_identity(cues)
    ):
        raise ValueError(
            "B continuity listening review does not match this candidate and cue list"
        )
    if (
        review.get("listening") != "passed_1x"
        or not has_text(review.get("reviewer"))
        or not has_text(review.get("note"))
    ):
        raise ValueError(
            "Listen to the dry candidate at 1x and record who checked the B continuity and what was heard"
        )
    return file_identity(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scene", type=int, required=True)
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    args = parser.parse_args()
    project = read_json(args.project)
    print(
        propose_group(
            project,
            read_json(args.runtime),
            args.output,
            args.scene,
            args.first,
            args.last,
            project.get("voice", {}),
        )
    )


if __name__ == "__main__":
    main()
