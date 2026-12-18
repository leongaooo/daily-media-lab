"""Deterministic local IDC score selection and cue-led continuous mixing."""

from datetime import date
import math

import numpy as np

from episode import read_json
from music_bed import duck_envelope, loop_bed, speech_activity

ROTATION_NAME = "idc-music-rotation.local.json"


def select_score(baseline, project, runtime_path, *, track_id=None):
    """Use the date rotation unless the edition explicitly selects a trusted track."""
    path = baseline.asset_directory / ROTATION_NAME
    if not path.is_file():
        runtime = read_json(runtime_path) if runtime_path.is_file() else {}
        configured = runtime.get("idc_music_rotation")
        if configured is None:
            return None
        if not isinstance(configured, str) or not configured.strip():
            raise ValueError("idc_music_rotation must point to a rotation JSON file")
        path = runtime_path.parent / configured
    if not isinstance(project.get("date_label"), str):
        raise ValueError("Local IDC rotation requires the programme date_label")
    policy = read_json(path)
    anchor = date.fromisoformat(policy["first_date"])
    episode = date.fromisoformat(project["date_label"])
    if episode < anchor and track_id is None:
        return None
    entries = policy["tracks"]
    if len(entries) != 3 or len({entry["id"] for entry in entries}) != 3:
        raise ValueError("IDC music rotation needs three distinct track IDs")
    fixed_mix = policy.get("fixed_mix")
    fields = {"bookends_db", "voice_db", "mixed_db", "audition_monitor_db", "output_db"}
    if (
        not isinstance(fixed_mix, dict)
        or set(fixed_mix) != fields
        or any(
            type(value) not in (float, int) or not math.isfinite(value)
            for value in fixed_mix.values()
        )
    ):
        raise ValueError("IDC music rotation requires the approved fixed mix levels")
    day = (episode - anchor).days
    if track_id is None:
        index = day % len(entries)
    else:
        ids = [entry["id"] for entry in entries]
        if track_id not in ids:
            raise ValueError(f"IDC score track is absent from the trusted rotation: {track_id}")
        index = ids.index(track_id)
    song = entries[index]
    return {**song, "path": str(path.parent / song["path"])}, {
        "date": episode.isoformat(),
        "index": index + 1,
        "track_id": entries[index]["id"],
        "source_start_seconds": entries[index]["source_start_seconds"],
        "fixed_mix": fixed_mix,
    }


def half_cosine(length):
    return (1 - np.cos(np.linspace(0, np.pi, length, dtype=np.float64))) / 2


def mix_rotation(music, body, cues, cuts, length, rate, selection):
    """Build the cue-led reference, then apply the approved three-channel gains."""
    from music_mixer import apply_levels, music_weight

    first, last = cuts
    voice = np.zeros((length, 2), dtype=np.float32)
    voice[first:last] = body
    active = speech_activity(voice[:, 0], rate)
    if not active.any():
        raise ValueError("IDC rotated music needs active frozen speech")
    if not np.isfinite(music).all():
        raise ValueError("IDC rotated score contains invalid samples")
    desired_start = round(selection["source_start_seconds"] * rate)
    source_start = min(desired_start, max(0, len(music) - length))
    bed, loops = loop_bed(music[source_start:], length, rate)

    dry_rms = float(np.sqrt(np.mean(voice[active] ** 2)))
    music_rms = float(np.sqrt(np.mean(bed[active] ** 2)))
    if music_rms < 1e-6:
        raise ValueError("IDC rotated score has no usable speech-under music")
    bed *= (dry_rms / music_rms) * 10 ** (-18 / 20)
    duck = duck_envelope(active, rate)
    bed *= (10 ** (-1.5 * duck / 20))[:, None]

    first_speech = first + round(cues[0]["audio_start"] * rate)
    last_speech = first + round(cues[-1]["speech_end"] * rate)
    if not first <= first_speech < last_speech <= last:
        raise ValueError("IDC music automation lies outside measured speech")
    lower_start = max(first_speech - round(2.1 * rate), first // 2)
    lower_end = max(first_speech - round(0.12 * rate), lower_start + 1)
    lift_start = min(
        max(last, last_speech + round(0.16 * rate)), last + (length - last) // 4
    )
    lift_end = min(lift_start + round(1.35 * rate), last + (length - last) // 2)
    attack = min(round(1.65 * rate), lower_start)
    release = min(round(3.0 * rate), max(1, (length - last) // 2))
    gain = np.ones(length, dtype=np.float32)
    opening_gain, closing_gain = 10 ** (10 / 20), 10 ** (12 / 20)
    gain[:attack] = opening_gain * half_cosine(attack)
    gain[attack:lower_start] = opening_gain
    gain[lower_start:lower_end] = opening_gain - (opening_gain - 1) * half_cosine(
        lower_end - lower_start
    )
    gain[lift_start:lift_end] = 1 + (closing_gain - 1) * half_cosine(
        lift_end - lift_start
    )
    gain[lift_end:] = closing_gain
    gain[-release:] *= half_cosine(release)[::-1]
    bed *= gain[:, None]
    fixed = selection["fixed_mix"]
    transitions = [lower_start, lower_end, lift_start, lift_end]
    weight = music_weight(length, *transitions)
    bookends = bed * weight
    body_music = bed - bookends
    assembled, _ = apply_levels(
        (voice, bookends, body_music),
        (fixed["voice_db"], fixed["bookends_db"], fixed["mixed_db"]),
        output_db=fixed["output_db"],
    )
    effective = {
        channel: fixed[channel] + fixed["output_db"]
        for channel in ("bookends_db", "voice_db", "mixed_db")
    }
    adjusted_voice_rms = dry_rms * 10 ** (effective["voice_db"] / 20)
    bed = bookends * 10 ** (effective["bookends_db"] / 20)
    bed += body_music * 10 ** (effective["mixed_db"] / 20)
    rms = float(np.sqrt(np.mean(bed[active] ** 2)))
    window = rate // 20
    levels = [
        [
            float(np.sqrt(np.mean(bed[cut - window : cut] ** 2))),
            float(np.sqrt(np.mean(bed[cut : cut + window] ** 2))),
        ]
        for cut in cuts
    ]
    return (
        assembled,
        bed,
        {
            "source_start_sample": source_start,
            "music_crossfade_repeats": loops,
            "speech_samples": [first_speech, last_speech],
            "transitions_samples": transitions,
            "fixed_mix": fixed,
            "effective_channel_db": effective,
            "body_relative_db": -18,
            "speech_duck_db": 1.5,
            "dry_voice_over_bed_rms_db": round(
                20 * np.log10(adjusted_voice_rms / rms), 2
            ),
            "music_rms_at_cuts": levels,
        },
    )
