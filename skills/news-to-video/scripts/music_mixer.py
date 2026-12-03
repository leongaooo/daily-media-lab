"""Build offline auditions and apply their settings to the same mix."""

import argparse
from base64 import b64encode
import io
import json
import math
from pathlib import Path
import tempfile

import numpy as np
import soundfile as sf

from episode import atomic_json, file_identity
from idc_bookends import RATE, ffmpeg

SKILL = Path(__file__).resolve().parents[1]


def narration(path, length, start, end):
    info = sf.info(path)
    if info.channels != 1:
        raise ValueError("Use the frozen mono narration WAV")
    raw = ffmpeg(
        "-i",
        path,
        "-map",
        "0:a:0",
        "-ac",
        1,
        "-ar",
        RATE,
        "-f",
        "f32le",
        "pipe:1",
        capture=True,
    )
    dry = np.frombuffer(raw, dtype="<f4")
    if len(dry) > end - start or len(dry) < end - start - RATE // 24:
        raise ValueError("Narration length differs from the declared body")
    aligned = np.zeros((length, 2), dtype=np.float32)
    aligned[start : start + len(dry)] = dry[:, None]
    return aligned


def music_weight(length, lower_start, lower_end, lift_start, lift_end):
    """Partition the music into two faders while retaining smooth handoffs."""
    weight = np.zeros(length, dtype=np.float32)
    fall = np.linspace(0, np.pi, lower_end - lower_start)
    rise = np.linspace(0, np.pi, lift_end - lift_start)
    weight[:lower_start] = 1
    weight[lower_start:lower_end] = (1 + np.cos(fall)) / 2
    weight[lift_start:lift_end] = (1 - np.cos(rise)) / 2
    weight[lift_end:] = 1
    return weight[:, None]


def make_stems(args):
    mixed, rate = sf.read(args.mix, dtype="float32", always_2d=True)
    if rate != RATE or mixed.shape[1] != 2 or not np.isfinite(mixed).all():
        raise ValueError(
            "Use the 48 kHz stereo PCM mix from the current music revision"
        )
    duration = len(mixed) / RATE
    body_start, body_end = args.body_start, args.body_end
    if not 0 <= body_start < body_end <= duration:
        raise ValueError("Body interval lies outside the audition")
    transitions = args.transitions
    if transitions is None:
        transitions = [
            max(0, body_start - 2.1),
            body_start,
            body_end,
            min(duration, body_end + 1.5),
        ]
    lower_start, lower_end, lift_start, lift_end = [
        round(second * RATE) for second in transitions
    ]
    if not (
        0 <= lower_start <= lower_end <= lift_start <= lift_end <= len(mixed)
        and lower_start < lower_end
        and lift_start < lift_end
    ):
        raise ValueError("Use two positive, ordered fader transition windows")
    dry = narration(
        args.voice, len(mixed), round(body_start * RATE), round(body_end * RATE)
    )
    reference_voice_db = getattr(args, "reference_voice_db", 0.0)
    dry *= 10 ** (reference_voice_db / 20)
    if args.bed:
        music, bed_rate = sf.read(args.bed, dtype="float32", always_2d=True)
        if (
            bed_rate != RATE
            or music.shape != mixed.shape
            or not np.isfinite(music).all()
        ):
            raise ValueError("Music stem must match the reference mix")
        if np.max(np.abs(dry + music - mixed)) > 2**-20:
            raise ValueError(
                "Frozen voice and supplied music do not reconstruct the mix"
            )
    else:
        # Legacy revisions retain an unprocessed dry stem and a PCM sum.
        music = mixed - dry
    weight = music_weight(len(mixed), lower_start, lower_end, lift_start, lift_end)
    bookends = music * weight
    body = music - bookends
    if np.max(np.abs(mixed - (dry + bookends + body))) > 2**-20:
        raise ValueError("Mixer stems do not reconstruct the reference mix")
    return (dry, bookends, body), {
        "duration": duration,
        "bodyStart": body_start,
        "bodyEnd": body_end,
        "title": args.title,
        "track": args.track,
    }


def encode_preview(pcm):
    buffer = io.BytesIO()
    sf.write(buffer, pcm, RATE, format="FLAC", subtype="PCM_24")
    decoded, rate = sf.read(io.BytesIO(buffer.getvalue()), dtype="float32")
    if (
        rate != RATE
        or decoded.shape != pcm.shape
        or np.max(np.abs(decoded - pcm)) > 2**-22
    ):
        raise ValueError("Audition stem lost samples or exceeded preview precision")
    return b64encode(buffer.getvalue()).decode("ascii")


def db_value(value):
    number = float(value)
    if not math.isfinite(number):
        raise argparse.ArgumentTypeError("Faders accept finite dB values")
    return number


def apply_levels(stems, levels, *, output_db=0.0):
    """Apply the requested faders and explicit output gain at the original scale."""
    anchor = max(levels)
    scaled = sum(
        stem.astype(np.float64) * 10 ** ((level - anchor) / 20)
        for stem, level in zip(stems, levels, strict=True)
    )
    peak = float(np.max(np.abs(scaled)))
    if peak == 0:
        return scaled, output_db
    peak_db = 20 * math.log10(peak)
    restored_db = anchor + output_db
    requested_peak_db = peak_db + restored_db
    if requested_peak_db >= 0:
        raise ValueError(
            f"Requested mix peak {requested_peak_db:+.1f} dBFS would clip. "
            "Lower a fader or specify an explicit --output-db."
        )
    # Dividing by the measured peak keeps the restore numerically stable.
    return (scaled / peak) * 10 ** (requested_peak_db / 20), output_db


def write_preview(output, stems, metadata, *, replace=False):
    if output.exists() and not replace:
        raise FileExistsError(output)
    template = (SKILL / "assets/music-mixer.html").read_text(encoding="utf-8")
    payload = {**metadata, "stems": [encode_preview(stem) for stem in stems]}
    json_payload = json.dumps(payload, ensure_ascii=True).replace("<", "\\u003c")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        staging = Path(work) / output.name
        staging.write_text(
            template.replace("MIXER_PAYLOAD_TOKEN", json_payload, 1),
            encoding="utf-8",
        )
        if replace:
            staging.replace(output)
        else:
            if output.exists():
                raise FileExistsError(output)
            staging.rename(output)


def publish_idc_preview(output, packaged, voice_path, title):
    """Recover the original faders from the validated PCM and applied gain curve."""
    rotation = packaged["score_rotation"]
    fixed = rotation["fixed_mix"]
    effective = rotation["effective_channel_db"]
    body_start, body_end = [frame * (RATE // 24) for frame in packaged["cuts"]]
    mix, rate = sf.read(packaged["mix"]["path"], dtype="float32", always_2d=True)
    bed, bed_rate = sf.read(
        packaged["music_bed"]["path"], dtype="float32", always_2d=True
    )
    if rate != RATE or bed_rate != RATE or mix.shape != bed.shape or mix.shape[1] != 2:
        raise ValueError("The IDC audition needs matching 48 kHz stereo masters")
    voice = narration(voice_path, len(mix), body_start, body_end)
    weight = music_weight(len(mix), *rotation["transitions_samples"])
    music_gain = weight * 10 ** (effective["bookends_db"] / 20) + (1 - weight) * 10 ** (
        effective["mixed_db"] / 20
    )
    base_bed = bed / music_gain
    bookends = base_bed * weight
    stems = (voice, bookends, base_bed - bookends)
    levels = (fixed["voice_db"], fixed["bookends_db"], fixed["mixed_db"])
    reconstructed, _ = apply_levels(stems, levels, output_db=fixed["output_db"])
    if (
        not np.isfinite(mix).all()
        or not np.isfinite(reconstructed).all()
        or np.max(np.abs(reconstructed - mix)) > 2**-20
    ):
        raise ValueError("Audition faders do not reconstruct the validated IDC mix")
    metadata = {
        "title": title,
        "track": packaged["inputs"]["music"]["attribution"],
        "duration": len(mix) / RATE,
        "bodyStart": body_start / RATE,
        "bodyEnd": body_end / RATE,
        "defaults": {
            "voice": fixed["voice_db"],
            "bookends": fixed["bookends_db"],
            "mixed": fixed["mixed_db"],
            "monitor": fixed["audition_monitor_db"],
        },
        "revision": packaged["mix"]["sha256"],
    }
    write_preview(output, stems, metadata, replace=True)
    return file_identity(output)


def emit(args):
    if args.output.exists():
        raise FileExistsError(args.output)
    stems, metadata = make_stems(args)
    if args.command == "preview":
        write_preview(args.output, stems, metadata)
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
        staging = Path(work) / args.output.name
        levels = (args.voice_db, args.bookends_db, args.mixed_db)
        combined, output_db = apply_levels(stems, levels, output_db=args.output_db)
        sf.write(staging, combined, RATE, subtype="PCM_24", format="WAV")
        if args.output.exists():
            raise FileExistsError(args.output)
        staging.rename(args.output)

    atomic_json(
        args.output.with_suffix(".mixer.json"),
        {
            "reference_mix": file_identity(args.mix),
            "frozen_voice": file_identity(args.voice),
            "bookends_db": args.bookends_db,
            "voice_db": args.voice_db,
            "output_db": output_db,
            "reference_voice_db": args.reference_voice_db,
            "mixed_db": args.mixed_db,
            "mix": file_identity(args.output),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preview", "apply"):
        config = commands.add_parser(command)
        config.add_argument("--mix", type=Path, required=True)
        config.add_argument("--voice", type=Path, required=True)
        config.add_argument("--bed", type=Path)
        config.add_argument("--reference-voice-db", type=db_value, default=0.0)
        config.add_argument("--body-start", type=float, required=True)
        config.add_argument("--body-end", type=float, required=True)
        config.add_argument("--transitions", type=float, nargs=4)
        config.add_argument("--output", type=Path, required=True)
        config.add_argument("--title", default="节目试听")
        config.add_argument("--track", default="本期配乐")
        if command == "apply":
            config.add_argument("--bookends-db", type=db_value, required=True)
            config.add_argument("--mixed-db", type=db_value, required=True)
            config.add_argument("--voice-db", type=db_value, default=0)
            config.add_argument("--output-db", type=db_value, default=0)
    try:
        emit(parser.parse_args())
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
