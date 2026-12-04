from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

import numpy as np
import soundfile as sf

from episode import atomic_json, file_identity
import idc_bookends


class IDCBookendTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.runtime = self.root / "runtime.json"
        self.baseline = SimpleNamespace(
            path=self.root / "baseline.json",
            document={"idc_bookends": True},
        )
        self.packages = [{"domain": "idc"}]
        self.project = {"idc_bookends": {}}
        self.score = self.root / "generated.wav"
        time = np.arange(10 * idc_bookends.RATE) / idc_bookends.RATE
        tone = 0.25 * np.sin(2 * np.pi * 330 * time)
        sf.write(self.score, np.column_stack((tone, tone)), idc_bookends.RATE)
        self.policy = {
            "path": self.score.name,
            "sha256": file_identity(self.score)["sha256"],
            "attribution": "Generated test tone",
            "rights": "Synthetic",
        }
        atomic_json(self.runtime, {"idc_bookend_music": self.policy})
        for name, color in (("opening", "navy"), ("closing", "purple")):
            frames = idc_bookends.BOOKEND_FRAMES[name]
            picture = self.root / f"{name}.mp4"
            idc_bookends.ffmpeg(
                "-f",
                "lavfi",
                "-i",
                f"color={color}:s=1920x1080:r=24",
                "-frames:v",
                frames,
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                picture,
            )
            self.project["idc_bookends"][name] = {
                "path": picture.name,
                "sha256": file_identity(picture)["sha256"],
                "frames": frames,
                "source_start": 0,
                "fade_in_seconds": 0.25,
                "fade_out_seconds": 0.25,
                "gain_db": 0,
            }

    def prepare(self):
        return idc_bookends.prepare(
            self.project, self.root, self.packages, self.baseline, self.runtime
        )

    def test_refuses_missing_ending_and_managed_wrong_score(self):
        ending = self.project["idc_bookends"].pop("closing")
        with self.assertRaisesRegex(ValueError, "requires opening and closing"):
            self.prepare()
        self.project["idc_bookends"]["closing"] = ending
        atomic_json(
            self.root / idc_bookends.POLICY_NAME,
            dict(self.policy, sha256="0" * 64),
        )
        with self.assertRaisesRegex(ValueError, "differs from the managed identity"):
            self.prepare()

    def test_refuses_nonstandard_bookend_lengths(self):
        for name, frames in idc_bookends.BOOKEND_FRAMES.items():
            with self.subTest(name=name):
                self.project["idc_bookends"][name]["frames"] = frames - 1
                with self.assertRaisesRegex(
                    ValueError, f"{name} must be {frames} frames"
                ):
                    self.prepare()
                self.project["idc_bookends"][name]["frames"] = frames

    def test_fixed_pictures_are_selected_outside_the_project(self):
        self.baseline.document["idc_bookend_visuals"] = "sealed_assets"
        with self.assertRaisesRegex(ValueError, "uses fixed column artwork"):
            self.prepare()

        pictures = {
            name: {key: row.pop(key) for key in idc_bookends.PICTURE_SETTINGS}
            for name, row in self.project["idc_bookends"].items()
        }
        with self.assertRaisesRegex(ValueError, "trusted IDC fixed picture policy"):
            self.prepare()
        policy = self.root / idc_bookends.PICTURE_POLICY_NAME
        atomic_json(
            policy, {"schema_version": 1, "asset_id": "column", "pictures": pictures}
        )
        prepared = self.prepare()
        self.assertEqual(prepared.visual_policy["policy"], file_identity(policy))
        self.assertEqual(
            prepared.opening["picture"]["sha256"], pictures["opening"]["sha256"]
        )
        with (self.root / pictures["opening"]["path"]).open("ab") as sealed:
            sealed.write(b"changed")
        with self.assertRaisesRegex(
            ValueError, "opening fixed picture checksum mismatch"
        ):
            self.prepare()

    def test_runtime_score_rotation_repeats_by_programme_date(self):
        config_folder = self.root / "config"
        config_folder.mkdir()
        config = config_folder / "rotation.json"
        levels = {
            "bookends_db": 38,
            "voice_db": 32,
            "mixed_db": 35,
            "audition_monitor_db": -24,
            "output_db": -34,
        }
        atomic_json(
            config,
            {
                "first_date": "2026-12-02",
                "fixed_mix": levels,
                "tracks": [
                    {
                        **self.policy,
                        "id": track,
                        "path": f"../{self.score.name}",
                        "source_start_seconds": 0,
                    }
                    for track in ("first", "second", "third")
                ],
            },
        )
        atomic_json(self.runtime, {"idc_music_rotation": "config/rotation.json"})
        days = [
            ("2026-12-02", "first"),
            ("2026-12-02", "first"),
            ("2026-12-03", "second"),
            ("2026-12-04", "third"),
            ("2026-12-05", "first"),
        ]
        for day, track in days:
            with self.subTest(day=day):
                self.project["date_label"] = day
                music = self.prepare().music
                self.assertEqual(Path(music["path"]), self.score)
                self.assertEqual(music["rotation"]["track_id"], track)
                self.assertEqual(music["rotation"]["fixed_mix"], levels)

    def test_preserves_picture_body_and_moves_caption(self):
        body = self.root / "body"
        body.mkdir()
        out = self.root / "out"
        out.mkdir()
        idc_bookends.ffmpeg(
            "-f",
            "lavfi",
            "-i",
            "color=green:s=1920x1080:r=24",
            "-frames:v",
            13,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            body / "video.mp4",
        )
        tone = np.zeros((13 * idc_bookends.FRAME_SAMPLES - 18, 2))
        sf.write(body / "mix.wav", tone, idc_bookends.RATE)
        atomic_json(
            body / "timeline.json",
            [
                {
                    "text": "正文",
                    "start": 0,
                    "end": 13 / 24,
                    "start_frame": 0,
                    "end_frame": 13,
                }
            ],
        )
        validation = {"remotion_editorial": {"picture_frame_count": 13}}
        atomic_json(body / "validation.json", validation)
        result = idc_bookends.compose(self.prepare(), body, out, validation)
        self.assertEqual(result["cuts"], [216, 229])
        self.assertEqual(result["frame_count"], 397)
        self.assertTrue(result["picture_pixels_preserved"])
        self.assertIn(
            "00:00:09,000", (out / "captions.srt").read_text(encoding="utf-8-sig")
        )
        self.assertEqual(len(result["cut_frames"]), 4)
