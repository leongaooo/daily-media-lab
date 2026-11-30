"""导演事件改变后，声音进退须随同一帧源改变；不触碰冻结干声。"""

import unittest
from pathlib import Path
import tempfile

import numpy as np
import soundfile as sf

from sound_tracks import add_tracks, resolve_event_tracks
from frozen_audio import file_hash


class EventSoundTests(unittest.TestCase):
    def test_music_source_window_and_four_fades_reach_the_mix(self):
        sample_rate = 8000
        voice = np.zeros(18 * sample_rate, dtype=np.float32)
        voice[9 * sample_rate : 11 * sample_rate] = 0.1
        original = np.repeat(voice[:, None], 2, axis=1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "music.wav"
            track = {
                "track_id": "opening",
                "path": path.name,
                "kind": "music",
                "start": 0,
                "duration": 9,
                "source_start": 1.18,
                "gain_db": 0,
                "duck_db": 0,
                "source_url": "original:test",
                "license": "MIT",
                "attribution": "synthetic audio fixture",
                "purpose": "measure both music-to-speech transitions",
            }
            source = np.repeat(
                np.linspace(0.12, 0.48, 120 * sample_rate, dtype=np.float32)[:, None],
                2,
                axis=1,
            )
            sf.write(path, source, sample_rate, subtype="FLOAT")
            track["sha256"] = file_hash(path)
            closing = {
                **track,
                "track_id": "closing",
                "start": 11,
                "duration": 7,
                "source_start": 112.20,
                "fade_in_seconds": 0.90,
            }
            output, receipts = add_tracks(
                original, voice, sample_rate, [track, closing], folder
            )
            body = slice(9 * sample_rate, 11 * sample_rate)
            np.testing.assert_array_equal(output[body], original[body])
            for settings, receipt, expected_in in zip(
                (track, closing), receipts, (8400, 7200), strict=True
            ):
                self.assertEqual(receipt["fade_curve"], "half_cosine")
                self.assertEqual(receipt["fade_in_samples"], expected_in)
                self.assertEqual(receipt["fade_out_samples"], 9600)
                source_begin = round(settings["source_start"] * sample_rate)
                self.assertEqual(receipt["source_start_sample"], source_begin)
                start = settings["start"] * sample_rate
                length = settings["duration"] * sample_rate
                segment = output[start : start + length]
                selected = source[source_begin : source_begin + length]
                np.testing.assert_array_equal(segment[[0, -1]], np.zeros((2, 2)))
                np.testing.assert_array_equal(
                    segment[expected_in:-9600], selected[expected_in:-9600]
                )
                for index in (expected_in // 2, -4800):
                    np.testing.assert_allclose(
                        segment[index], selected[index] * 0.5, atol=0.0001
                    )

            for changes, error in (
                ({"fade_seconds": 1}, "separate fade"),
                ({"fade_in_seconds": 10}, "fades overlap"),
                ({"source_start": 115}, "source is too short"),
                ({"source_start": float("inf")}, "finite and nonnegative"),
            ):
                with self.subTest(changes=changes):
                    with self.assertRaisesRegex(ValueError, error):
                        add_tracks(
                            original, voice, sample_rate, [{**track, **changes}], folder
                        )

    def test_fractional_frame_voice_tail_is_preserved(self):
        sample_rate, samples = 24000, 196193
        voice = np.zeros(samples, dtype=np.float32)
        mix = np.zeros((samples, 2), dtype=np.float32)
        events = {"result": {"start_frame": 0, "end_frame": 197}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "air.wav"
            sf.write(path, np.zeros(197000), sample_rate)
            track = {
                "track_id": "tail",
                "path": "air.wav",
                "sha256": file_hash(path),
                "kind": "ambience",
                "gain_db": -50,
                "source_url": "original:test",
                "license": "MIT",
                "attribution": "synthetic boundary fixture",
                "purpose": "test fractional tail without touching frozen voice",
                "timing": {"start_event": "result", "end_event": "result"},
            }
            with self.assertRaisesRegex(ValueError, "range"):
                add_tracks(
                    mix,
                    voice,
                    sample_rate,
                    resolve_event_tracks([track], events, 24),
                    folder,
                )
            track["timing"]["end_offset_frames"] = -1
            output, receipt = add_tracks(
                mix,
                voice,
                sample_rate,
                resolve_event_tracks([track], events, 24),
                folder,
            )
            self.assertEqual(len(output), samples)
            self.assertEqual(receipt[0]["decoded_samples_used"], 196000)
            self.assertTrue(np.array_equal(voice, np.zeros(samples, dtype=np.float32)))

    def test_shifted_event_moves_track_without_mutating_input(self):
        tracks = [
            {
                "track_id": "panel",
                "timing": {"start_event": "panel", "end_event": "panel"},
            }
        ]
        first = resolve_event_tracks(
            tracks, {"panel": {"start_frame": 24, "end_frame": 48}}, 24
        )
        shifted = resolve_event_tracks(
            tracks, {"panel": {"start_frame": 48, "end_frame": 72}}, 24
        )
        self.assertEqual((first[0]["start"], shifted[0]["start"]), (1, 2))
        self.assertEqual(first[0]["duration"], shifted[0]["duration"])
        self.assertNotIn("start", tracks[0])

    def test_absolute_and_event_timing_cannot_compete(self):
        with self.assertRaisesRegex(ValueError, "absolute"):
            resolve_event_tracks([{"start": 0, "timing": {}}], {}, 24)

    def test_unknown_event_and_reverse_interval_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "existing"):
            resolve_event_tracks([{"timing": {"start_event": "absent"}}], {}, 24)
        with self.assertRaisesRegex(ValueError, "positive"):
            resolve_event_tracks(
                [{"timing": {"start_event": "x", "end_event": "x"}}],
                {"x": {"start_frame": 48, "end_frame": 24}},
                24,
            )


if __name__ == "__main__":
    unittest.main()
