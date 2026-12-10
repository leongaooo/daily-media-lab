"""Check candidate identity and the continuity boundaries in the normal freeze path."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

from episode import atomic_json, file_identity, read_json
from frozen_audio import load_final
from production import freeze_narration
from render import timeline
from voice_review import load_group


class VoiceReviewTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = {
            "title": "测试",
            "scenes": [{"segments": [{"text": "看输入。"}, {"text": "看结果。"}]}],
        }
        self.process = {"voice_id": "b-male-v1", "backend": "fixture"}
        self.baseline = SimpleNamespace(
            document={
                "voice": {
                    "id": "b-male-v1",
                    "generation_speed": 1.15,
                    "backend": "fixture",
                },
                "captions": {"max_chars": 20},
            }
        )
        self.runtime = self.root / "runtime.json"
        atomic_json(self.runtime, {})

    def prepare(self, *_args):
        output = _args[4]
        wave = np.sin(np.arange(48000) * 0.03).astype("float32") * 0.1
        sf.write(output / "voice.wav", wave, 24000, subtype="PCM_16")
        cues = [
            {
                "scene": 0,
                "text": "看输入。",
                "start": 0.0,
                "speech_end": 0.9,
                "end": 1.0,
            },
            {
                "scene": 0,
                "text": "看结果。",
                "start": 1.0,
                "speech_end": 1.9,
                "end": 2.0,
            },
        ]
        return 2, wave, None, cues, 24000, self.process

    def freeze(self, **kwargs):
        return freeze_narration(
            self.project,
            self.root / "project.json",
            self.baseline,
            self.runtime,
            **kwargs,
        )

    def test_unreviewed_candidate_cannot_freeze_and_reviewed_bytes_are_copied(self):
        with (
            patch("production.require_caption_text"),
            patch("render.prepare_narration", side_effect=self.prepare) as prepare,
        ):
            pending = self.freeze()
            self.assertEqual(self.freeze(), pending)
            self.assertEqual(prepare.call_count, 1)
            review_path = pending["voice_review"]
            with self.assertRaisesRegex(ValueError, "Listen to the dry candidate"):
                self.freeze(voice_review=review_path)
            data = read_json(review_path)
            data.update(
                listening="passed_1x", reviewer="Fixture operator", note="Fixture only"
            )
            atomic_json(review_path, data)
            result = self.freeze(voice_review=review_path)
            self.assertEqual(result["continuity_review"], file_identity(review_path))
            self.assertEqual(result["sha256"], file_identity(pending["wave"])["sha256"])
            self.assertEqual(prepare.call_count, 1)
            voice = read_json(self.root / "audio/voice-config.json")
            audio_project = {**self.project, "voice": voice}
            duration, *_ = load_final(audio_project, self.root)
            self.assertEqual(duration, 2)

    def test_candidate_cue_tampering_is_rejected_before_freeze(self):
        with (
            patch("production.require_caption_text"),
            patch("render.prepare_narration", side_effect=self.prepare),
        ):
            pending = self.freeze()
            atomic_json(pending["cues"], [])
            with self.assertRaisesRegex(ValueError, "cues changed"):
                self.freeze(voice_review=pending["voice_review"])
            self.assertFalse((self.root / "audio/freeze-receipt.json").exists())

    def test_reviewed_continuous_audio_preserves_pause_and_measured_caption_edges(self):
        candidate = self.root / "continuous.wav"
        wave = np.sin(np.arange(24000) * 0.05).astype("float32") * 0.2
        sf.write(candidate, wave, 24000, subtype="PCM_16")
        path = self.root / "group.json"
        report = {
            "schema_version": 1,
            "scene": 0,
            "first": 0,
            "last": 1,
            "spoken": ["看输入。", "看结果。"],
            "wave": file_identity(candidate),
            "processing_identity": self.process,
            "review": {
                "listening": "same_voice",
                "wording_and_timing": "verified",
                "note": "Fixture fields",
            },
            "cues": [
                {"start_sample": 0, "speech_end_sample": 9000},
                {"start_sample": 12000, "speech_end_sample": 23600},
            ],
        }
        atomic_json(path, report)
        interval, item = load_group(path, self.project, self.process)
        self.assertEqual(interval, (0, 0, 1))
        _, voice, _, cues = timeline([item], None, 24)
        self.assertEqual([cue["text"] for cue in cues], report["spoken"])
        self.assertEqual((cues[0]["speech_end"], cues[1]["start"]), (0.475, 0.6))
        self.assertGreater(float(np.max(np.abs(voice[13200:14400]))), 0.3)
        report["cues"][1]["start_sample"] = 8000
        atomic_json(path, report)
        with self.assertRaisesRegex(ValueError, "positive, ordered"):
            load_group(path, self.project, self.process)
        report["spoken"][1] = "变更后的词。"
        atomic_json(path, report)
        with self.assertRaisesRegex(ValueError, "differs from the locked wording"):
            load_group(path, self.project, self.process)
