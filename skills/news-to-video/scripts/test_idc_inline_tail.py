import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from episode import atomic_json, file_identity
from idc_bookends import FRAME_SAMPLES, RATE
from idc_inline_tail import (
    MUSIC_LEAD_FRAMES,
    TAIL_FRAMES,
    display_copy,
    mix_tail,
    prepare,
)
from idc_music_rotation import ROTATION_NAME, select_score
from production_contract import Baseline


class CenteredTailTest(unittest.TestCase):
    def setUp(self):
        self.closing = {"subject": "三亚崖州湾", "tracking": ["实际开工", "服务上线"]}

    def test_tracking_is_edition_specific_and_single_line(self):
        self.assertEqual(display_copy(self.closing), self.closing)
        for tracking in (
            [],
            ["服务上线\n"],
            ["服务上线", "服务上线"],
            ["服务上线"] * 4,
        ):
            with (
                self.subTest(tracking=tracking),
                self.assertRaisesRegex(ValueError, "tracking"),
            ):
                display_copy({**self.closing, "tracking": tracking})

    def test_non_idc_and_old_baseline_leave_existing_composition_untouched(self):
        current = Baseline(
            Path("candidate.json"), "0" * 64, {"idc_inline_tail": "centered"}, "active"
        )
        old = Baseline(Path("candidate.json"), "0" * 64, {}, "active")
        self.assertIsNone(prepare({}, Path(), [{"domain": "web3"}], current, Path()))
        self.assertIsNone(prepare({}, Path(), [{"domain": "idc"}], old, Path()))

    @patch("idc_inline_card.layers")
    def test_public_music_identity_is_bound(self, _layers):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            baseline = Baseline(
                root / "baseline.json",
                "0" * 64,
                {"idc_inline_tail": "centered"},
                "active",
            )
            score = root / "score.wav"
            font = root / "font.ttc"
            score.write_bytes(b"score test identity")
            font.write_bytes(b"font test identity")
            runtime = root / "runtime.json"
            atomic_json(
                runtime,
                {
                    "font": str(font),
                    "idc_bookend_music": {
                        "id": "public-fixture",
                        "path": score.name,
                        "sha256": file_identity(score)["sha256"],
                        "rights": "fixture",
                        "attribution": "fixture",
                        "source_start_seconds": 0.5,
                    },
                },
            )
            project = {"idc_editorial": {"closing": self.closing}}
            inputs = prepare(project, root, [{"domain": "idc"}], baseline, runtime)
            self.assertEqual(inputs["score"]["start_sample"], RATE // 2)
            self.assertEqual(inputs["font"], inputs["bold_font"])
            project["idc_editorial"]["closing"]["score_track_id"] = (
                "private-unconfigured"
            )
            with self.assertRaisesRegex(ValueError, "absent from trusted"):
                prepare(project, root, [{"domain": "idc"}], baseline, runtime)
            project["idc_editorial"]["closing"]["score_track_id"] = "public-fixture"
            inputs = prepare(project, root, [{"domain": "idc"}], baseline, runtime)
            self.assertEqual(inputs["score"]["id"], "public-fixture")
            score.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                prepare(project, root, [{"domain": "idc"}], baseline, runtime)

    def test_explicit_track_uses_configured_rotation_without_changing_daily_default(
        self,
    ):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            baseline = Baseline(root / "baseline.json", "0" * 64, {}, "active")
            atomic_json(
                root / ROTATION_NAME,
                {
                    "first_date": "2026-12-02",
                    "tracks": [
                        {
                            "id": "volcano-cello",
                            "path": "cello.wav",
                            "source_start_seconds": 30.6,
                        },
                        {
                            "id": "corporate",
                            "path": "corporate.wav",
                            "source_start_seconds": 0,
                        },
                        {"id": "other", "path": "other.wav", "source_start_seconds": 0},
                    ],
                    "fixed_mix": {
                        "bookends_db": 0,
                        "voice_db": 0,
                        "mixed_db": 0,
                        "audition_monitor_db": 0,
                        "output_db": 0,
                    },
                },
            )
            project = {"date_label": "2026-12-18"}
            runtime = root / "runtime.json"
            scheduled = select_score(baseline, project, runtime)
            selected = select_score(
                baseline, project, runtime, track_id="volcano-cello"
            )
            self.assertEqual(scheduled[1]["track_id"], "corporate")
            self.assertEqual(selected[1]["track_id"], "volcano-cello")
            self.assertEqual(selected[1]["source_start_seconds"], 30.6)
            with self.assertRaisesRegex(ValueError, "absent from the trusted rotation"):
                select_score(baseline, project, runtime, track_id="not-configured")

    def test_score_window_leaves_frozen_body_at_unity_and_settles(self):
        body_frames = 100
        body_samples = body_frames * FRAME_SAMPLES
        body = np.full((body_samples, 2), 0.15, dtype="float32")
        score = np.full((10 * RATE, 2), 0.4, dtype="float32")
        mix, start = mix_tail(body, score, body_frames, 0)
        self.assertEqual(start, (body_frames - MUSIC_LEAD_FRAMES) * FRAME_SAMPLES)
        self.assertEqual(len(mix), body_samples + TAIL_FRAMES * FRAME_SAMPLES)
        np.testing.assert_array_equal(mix[: start + 1], body[: start + 1])
        self.assertGreater(float(mix[body_samples].max()), 0)
        np.testing.assert_array_equal(mix[-100:], np.zeros((100, 2)))
        with self.assertRaisesRegex(ValueError, "excerpt exceeds"):
            mix_tail(body, score[:RATE], body_frames, 0)


if __name__ == "__main__":
    unittest.main()
