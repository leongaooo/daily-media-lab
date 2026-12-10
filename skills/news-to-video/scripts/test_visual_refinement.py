"""Prevent IDC card-only previews and stale mixed shots from qualifying as delivery."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from episode import atomic_json, file_identity
from production_contract import verify_visual_refinement
from render import require_backend_scope


class VisualRefinementTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.editorial = SimpleNamespace(
            packages=[{"domain": "idc"}], episode={"episode_id": "fixture"}
        )
        self.voice = {"sha256": "voice", "sample_rate": 24000}
        self.baseline = SimpleNamespace(sha256="baseline")
        shot = {
            "shot_id": "mixed",
            "start_frame": 0,
            "end_frame": 2,
            "source": {"path": "scene.blend", "sha256": "blender"},
            "dependencies": [{"path": "overlay.svg", "sha256": "overlay"}],
            "facts": {"evidence_ids": ["fixture-proof"]},
            "media": {"source_first_frame": 1, "pattern": "frame-%d.png"},
            "receipt": "frames.json",
        }
        self.manifest = {"shots": [shot]}
        self.project = {
            "animatic_review_receipt": "animatic.json",
            "visual_refinement": {
                "shots": [
                    {"shot_id": "mixed", "mode": "2d", "asset": "overlay.svg"},
                    {"shot_id": "mixed", "mode": "3d", "asset": "scene.blend"},
                ],
            },
        }
        receipt = {"frames": {"frame-1.png": "first", "frame-2.png": "last"}}
        sample_dir = self.root / "sample"
        sample_dir.mkdir()
        atomic_json(self.root / "frames.json", receipt)
        atomic_json(sample_dir / "frames.json", receipt)
        atomic_json(sample_dir / "shots.json", self.manifest)
        atomic_json(sample_dir / "project.json", {"narrative_manifest": "shots.json"})
        atomic_json(
            sample_dir / "motion.json",
            {
                "narrative_shots": [
                    {"shot_id": "mixed", "start_frame": 0, "end_frame": 2}
                ]
            },
        )
        atomic_json(self.root / "animatic.json", {"test": "sample identity"})
        self.sample_dir = sample_dir
        self.bind_encoded_master()
        self.preview = {
            "validation": {"path": str(sample_dir / "validation.json")},
            "visual_path": "narrative_v1",
            "voice_window": {"source": self.voice, "start_sample": 0},
            "baseline": {"sha256": self.baseline.sha256},
            "scope": {"evidence_ids": ["fixture-proof"]},
            "project": {"path": str(sample_dir / "project.json")},
            "motion_report": {"path": str(sample_dir / "motion.json")},
            "observations": [{"shot_id": "mixed"}],
            "preview": {"sha256": "mp4"},
        }

    def bind_encoded_master(self):
        atomic_json(
            self.sample_dir / "validation.json",
            {
                "sealed_masters": {
                    "manifest": file_identity(self.sample_dir / "shots.json"),
                    "receipts": {
                        "mixed": file_identity(self.sample_dir / "frames.json")
                    },
                }
            },
        )

    def verify(self, require_director_review=False):
        with patch(
            "production_contract.validate_animatic_receipt", return_value=self.preview
        ):
            return verify_visual_refinement(
                self.project,
                self.root,
                self.editorial,
                self.manifest,
                self.root,
                self.voice,
                self.baseline,
                require_director_review=require_director_review,
            )

    def test_idc_requires_plan_and_non_idc_can_use_existing_path(self):
        self.project.clear()
        with self.assertRaisesRegex(ValueError, "reviewed 2D and 3D"):
            self.verify()
        self.editorial.packages = [{"domain": "web3"}]
        self.assertIsNone(self.verify())

    def test_checks_actual_mixed_preview_and_frozen_voice(self):
        self.assertEqual(self.verify()["visual_path"], "narrative_v1")
        self.preview["visual_path"] = "legacy"
        with self.assertRaisesRegex(
            ValueError, "selected baseline, narrative and frozen voice"
        ):
            self.verify()

    def test_static_only_needs_an_explicit_editorial_exception(self):
        plan = self.project["visual_refinement"]
        plan["shots"].pop()
        with self.assertRaisesRegex(ValueError, "observed 3D"):
            self.verify()
        plan["three_d_omission_reason"] = (
            "The story compares independent source figures."
        )
        self.assertIsNotNone(self.verify())

    def test_rejects_stale_preview_pixels(self):
        atomic_json(
            self.root / "sample/frames.json",
            {"frames": {"frame-1.png": "old", "frame-2.png": "last"}},
        )
        with self.assertRaisesRegex(ValueError, "seal changed after encoding"):
            self.verify()
        self.bind_encoded_master()
        with self.assertRaisesRegex(ValueError, "different sealed pixels"):
            self.verify()

    def test_rejects_unused_3d_source_and_unobserved_shot(self):
        self.project["visual_refinement"]["shots"][1]["asset"] = "unused.blend"
        with self.assertRaisesRegex(ValueError, "shared editable 3d"):
            self.verify()
        self.preview["observations"].clear()
        with self.assertRaisesRegex(ValueError, "must be observed"):
            self.verify()

    def test_rejects_previous_legacy_refinement_command(self):
        project = {"episode_id": "fixture", "production_mode": "daily_editorial"}
        args = SimpleNamespace(backend_only=True, legacy_reproduction=False)
        with self.assertRaisesRegex(ValueError, "cannot use the legacy preview"):
            require_backend_scope(project, args)
        require_backend_scope({**project, "narrative_version": 1}, args)
        args.legacy_reproduction = True
        require_backend_scope(project, args)

    def test_director_can_record_the_evidence_limit_for_a_source_only_story(self):
        with self.assertRaisesRegex(ValueError, "needs a director_review"):
            self.verify(require_director_review=True)
        director = {
            "schema_version": 1,
            "kind": "source_only",
            "evidence_ids": ["fixture-proof"],
            "reason": "The release states the result and provides no engineering diagram.",
        }
        self.project["visual_refinement"]["director_review"] = director
        self.assertEqual(
            self.verify(require_director_review=True)["director_review"], director
        )

    def test_director_mechanism_needs_ordered_distinct_sealed_frames(self):
        self.manifest["shots"][0]["end_frame"] = 3
        sample_dir = self.root / "sample"
        atomic_json(sample_dir / "shots.json", self.manifest)
        atomic_json(
            sample_dir / "motion.json",
            {
                "narrative_shots": [
                    {"shot_id": "mixed", "start_frame": 0, "end_frame": 3}
                ]
            },
        )
        frames = []
        for index, color in enumerate(("black", "grey", "white")):
            image = sample_dir / f"frame-{index + 1}.png"
            Image.new("RGB", (16, 16), color).save(image)
            frames.append({"index": index, "sample": file_identity(image)})
        seal = {
            "frames": {
                Path(frame["sample"]["path"]).name: frame["sample"]["sha256"]
                for frame in frames
            }
        }
        atomic_json(self.root / "frames.json", seal)
        atomic_json(sample_dir / "frames.json", seal)
        self.bind_encoded_master()
        director = {
            "schema_version": 1,
            "kind": "mechanism",
            "evidence_ids": ["fixture-proof"],
            "demonstrations": [
                {
                    "shot_id": "mixed",
                    "mode": "2d",
                    "asset": "overlay.svg",
                    "material_use": "adapted",
                    "reuse_reason": "Adapt the reusable pipe for this topology.",
                    "subject": "Pipe",
                    "trigger": "Valve opens",
                    "change": "Flow reaches the left pipe",
                    "result": "Reservoir fills",
                    "frames": frames,
                }
            ],
        }
        self.project["visual_refinement"]["director_review"] = director
        self.assertEqual(
            self.verify(require_director_review=True)["director_review"], director
        )
        original = frames[2]["sample"]
        frames[2]["sample"] = frames[0]["sample"]
        with self.assertRaisesRegex(ValueError, "differs from the reviewed master"):
            self.verify(require_director_review=True)
        frames[2]["sample"] = original
        frames[2]["index"] = 1
        with self.assertRaisesRegex(ValueError, "indices must be ordered"):
            self.verify(require_director_review=True)


if __name__ == "__main__":
    unittest.main()
