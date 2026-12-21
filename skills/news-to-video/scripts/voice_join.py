"""Smooth only the outer weak margins of newly synthesized B narration clips."""

import numpy as np


def onset_lead(levels):
    """Choose a fade length from the rise before the first strong 10 ms window."""
    if (
        len(levels) >= 5
        and np.all(levels[-5:] > -43)
        and np.all(np.diff(levels[-5:]) > 0)
    ):
        return 115
    if len(levels) >= 3 and np.all(np.diff(levels[-3:]) > 0) and levels[-1] > -45:
        return 80
    return 55


def measure(item):
    """Measure before master gain. Reviewed groups keep every sample and cue."""
    audio = item["audio"]
    if "group_cues" in item:
        return 0, len(audio), 0
    window = item["sr"] // 100
    blocks = audio[: len(audio) // window * window].reshape(-1, window)
    power = np.mean(np.square(blocks, dtype=np.float64), axis=1)
    levels = 10 * np.log10(power + 1e-15)
    active = np.flatnonzero(levels > -30)
    if not len(active):
        raise ValueError(
            "No measurable B narration above -30 dBFS; review the dry clip"
        )
    first = int(active[0])
    return first * window, (int(active[-1]) + 1) * window, onset_lead(levels[:first])


def smooth_clips(items, clips):
    """Return normalized clips, absolute cue starts in seconds and exact sample count.

    The measured speech core is immutable. Trim only the lead of subsequent
    independent clips and credit both retained margins toward the pause.
    """
    sr = items[0]["sr"]
    if any(item["sr"] != 24000 for item in items):
        raise ValueError("B narration joins require mono 24 kHz clips")
    samples_per_ms = sr // 1000
    starts = []
    result = []
    cursor = 0
    previous_tail = 0
    for index, (item, source) in enumerate(zip(items, clips, strict=True)):
        onset, release, lead_ms = measure(item)
        cut = max(0, onset - 130 * samples_per_ms) if index else 0
        # Quantize only at the final WAV write, exactly as in the original master.
        clip = source[cut:].astype(np.float64)
        head = onset - cut
        if index:
            previous = items[index - 1]
            text = (
                previous["group_cues"][-1]["text"]
                if "group_cues" in previous
                else previous["text"]
            )
            pause_ms = (
                280
                if text.rstrip().endswith(("。", "？", "！", ".", "?", "!"))
                else 180
            )
            cursor += max(0, pause_ms * samples_per_ms - previous_tail - head)
        starts.append(cursor / sr)
        # Keep the last 9 ms before onset at full gain, even on a short lead.
        fade_end = max(0, head - 9 * samples_per_ms)
        fade_start = max(0, head - lead_ms * samples_per_ms)
        clip[:fade_start] = 0
        clip[fade_start:fade_end] *= (
            np.sin(np.linspace(0, np.pi / 2, fade_end - fade_start)) ** 2
        )
        previous_tail = len(source) - release
        if index + 1 < len(items) and previous_tail > 12 * samples_per_ms:
            # A short tail uses the beginning of the same curve, never a hard cut.
            begin = release - cut + 12 * samples_per_ms
            curve = np.cos(np.linspace(0, np.pi / 2, 72 * samples_per_ms)) ** 2
            end = min(len(clip), begin + len(curve))
            clip[begin:end] *= curve[: end - begin]
            clip[end:] = 0
        result.append(clip)
        cursor += len(clip)
    return result, starts, cursor + 100 * samples_per_ms
