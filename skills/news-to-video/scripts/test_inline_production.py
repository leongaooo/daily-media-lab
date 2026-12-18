import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from episode import atomic_json, file_identity
import production_contract
from production_contract import Baseline, inline_editorial_timing
from upgrade import BASELINE, Change, check_accepted_media


class InlineProductionTest(unittest.TestCase):
    def setUp(self):
        self.baseline = Baseline(
            Path("assets/production-baseline.json"),
            "0" * 64,
            {"idc_editorial": "inline"},
            "active",
        )
        self.packages = [{"domain": "idc"}]
        self.project = {"idc_editorial": {"first_sentence_end_cue": 2}}
        self.cues = [{"audio_end": 1.5}, {"audio_end": 5.0}]

    def timing(self):
        return inline_editorial_timing(
            self.project, self.cues, self.packages, self.baseline
        )

    def test_exact_five_second_edge_allows_multiple_cues(self):
        self.assertEqual(
            self.timing(),
            {
                "mode": "inline",
                "first_sentence_end_cue": 2,
                "first_sentence_end_seconds": 5.0,
            },
        )
        self.cues[1].update(audio_end=5.0001, end=5.0)
        with self.assertRaisesRegex(ValueError, "within 5 seconds"):
            self.timing()

    def test_rejects_standalone_packaging_and_invalid_cue_marker(self):
        self.project["idc_bookends"] = {}
        with self.assertRaisesRegex(ValueError, "standalone"):
            self.timing()
        del self.project["idc_bookends"]
        for value in (True, 0, 3, 1.5):
            self.project["idc_editorial"]["first_sentence_end_cue"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "one-based"):
                self.timing()
        del self.project["idc_editorial"]
        with self.assertRaisesRegex(ValueError, "requires"):
            self.timing()

    def test_non_idc_and_historical_baseline_skip_inline_timing(self):
        project = {"idc_bookends": {}}
        self.assertIsNone(
            inline_editorial_timing(project, [], [{"domain": "web3"}], self.baseline)
        )
        historical = Baseline(
            self.baseline.path, "1" * 64, {"idc_bookends": True}, "candidate"
        )
        self.assertIsNone(inline_editorial_timing(project, [], self.packages, historical))

    def test_history_is_pinned_and_uses_original_asset_directory(self):
        assets = production_contract.ASSETS
        data = (assets / production_contract.BASELINE_NAME).read_bytes()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "baseline-history"
            archive.mkdir()
            checksum = hashlib.sha256(data).hexdigest()
            snapshot = archive / f"{checksum}.json"
            snapshot.write_bytes(data)
            with patch.object(production_contract, "ASSETS", root):
                result = production_contract.resolve_baseline(snapshot, checksum)
                self.assertEqual(result.asset_directory, root.resolve())
                with self.assertRaisesRegex(ValueError, "bundled"):
                    production_contract.resolve_baseline(snapshot, "f" * 64)
                snapshot.write_bytes(data + b"\n")
                with self.assertRaisesRegex(ValueError, "checksum"):
                    production_contract.resolve_baseline(snapshot, checksum)

    def test_upgrade_allows_signed_candidate_new_mode_only_for_inline_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            video = root / "video.mp4"
            captions = root / "captions.srt"
            validation = root / "validation.json"
            receipt = root / "production-receipt.json"
            video.write_bytes(b"fixture video identity")
            captions.write_bytes(b"fixture caption identity")
            version = "2026.12.18-1"
            candidate = Change(
                BASELINE, None, json.dumps({"idc_editorial": "inline"}).encode()
            )
            baseline = {"version": version, "sha256": candidate.after, "selected_by": "active"}
            timing = self.timing()
            atomic_json(
                validation,
                {
                    "production_baseline": baseline,
                    "full_decode_passed": True,
                    "idc_editorial": timing,
                },
            )
            production = {
                "schema_version": 1,
                "kind": "production_delivery",
                "mode": "new",
                "baseline": baseline,
                "previous_delivery": None,
                "episode": {"episode_id": "test-inline-new"},
                "inputs": {"idc_editorial": timing},
                "artifacts": {
                    "video.mp4": file_identity(video),
                    "captions.srt": file_identity(captions),
                    "validation.json": file_identity(validation),
                },
            }

            def verify():
                atomic_json(receipt, production)
                return check_accepted_media(
                    {
                        "version": version,
                        "accepted_media": {
                            "video": file_identity(video),
                            "captions": file_identity(captions),
                            "production_receipt": file_identity(receipt),
                        },
                    },
                    {"local": [candidate]},
                )

            self.assertEqual(verify()["episode_id"], "test-inline-new")
            production["inputs"] = {}
            with self.assertRaisesRegex(ValueError, "inline editorial delivery"):
                verify()
            production["inputs"] = {"idc_editorial": timing}
            production["previous_delivery"] = file_identity(video)
            with self.assertRaisesRegex(ValueError, "isolated inline"):
                verify()

            # A centered-tail release cannot be approved against a body-only encode.
            production["previous_delivery"] = None
            candidate = Change(
                BASELINE,
                None,
                json.dumps(
                    {"idc_editorial": "inline", "idc_inline_tail": "centered"}
                ).encode(),
            )
            baseline["sha256"] = candidate.after
            encoded = {
                "production_baseline": baseline,
                "full_decode_passed": True,
                "idc_editorial": timing,
            }
            atomic_json(validation, encoded)
            production["artifacts"]["validation.json"] = file_identity(validation)
            with self.assertRaisesRegex(ValueError, "encoded centered tail"):
                verify()

            tail_inputs = {"copy": {"tracking": ["开工公告"]}}
            encoded["idc_inline_tail"] = {
                "inputs": tail_inputs,
                "full_decode_passed": True,
                "video": file_identity(video),
                "captions": file_identity(captions),
            }
            atomic_json(validation, encoded)
            production["artifacts"]["validation.json"] = file_identity(validation)
            production["idc_inline_tail"] = tail_inputs
            self.assertEqual(verify()["episode_id"], "test-inline-new")


if __name__ == "__main__":
    unittest.main()
