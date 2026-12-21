"""Check candidate identity and the continuity boundaries in the normal freeze path."""

from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

from episode import atomic_json, file_identity, read_json
from frozen_audio import load_final
from production import SMOOTH_JOIN, freeze_narration, new_voice_join
from render import timeline
from voice_join import onset_lead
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

    def test_rollout_requires_new_issue_and_beijing_day(self):
        issue = SimpleNamespace(plan={"publish_date": "2026-12-22"})
        with patch("production.beijing_day", return_value=date(2026, 12, 21)):
            self.assertIsNone(new_voice_join("new", issue))
        with patch("production.beijing_day", return_value=date(2026, 12, 22)):
            self.assertEqual(new_voice_join("new", issue), SMOOTH_JOIN)
            self.assertIsNone(new_voice_join("revalidate", issue))
            issue.plan["publish_date"] = "2026-12-21"
            self.assertIsNone(new_voice_join("new", issue))

    def clips(self):
        # Quiet lead and decay surround an exact 200 ms core.
        samples = np.arange(12000)
        wave = np.sin(2 * np.pi * samples / 120)
        wave *= np.where((samples >= 4800) & (samples < 9600), 0.2, 0.004)
        return [
            dict(audio=wave.astype("float32"), sr=24000, scene=0, text=segment["text"])
            for segment in self.project["scenes"][0]["segments"]
        ]

    def test_pause_credits_retained_margins_and_preserves_core(self):
        items = self.clips()
        _, original, _, _ = timeline(items, None, 24)
        for punctuation, expected_gap in (("。", 0.28), ("，", 0.23)):
            items[0]["text"] = "看输入" + punctuation
            duration, wave, _, cues = timeline(items, None, 24, smooth_join=True)
            onset = round((cues[1]["start"] + 0.13) * 24000)
            self.assertEqual(onset - 9600, round(expected_gap * 24000))
            self.assertEqual(cues[0]["end"], cues[1]["start"])
            self.assertEqual(cues[-1]["end"], duration)
            for start in (4800, onset):
                np.testing.assert_array_equal(
                    wave[start : start + 4800], original[7200:12000]
                )
            self.assertFalse(wave[9600 + 84 * 24 : onset - 55 * 24].any())
            self.assertTrue(wave[onset - 9 * 24 : onset].any())

    def test_onset_protection_and_unmeasurable_speech(self):
        self.assertEqual(onset_lead(np.array([-56, -55, -55])), 55)
        self.assertEqual(onset_lead(np.array([-48, -40, -35])), 80)
        self.assertEqual(onset_lead(np.array([-42, -40, -39, -34, -31])), 115)
        items = self.clips()
        for count in (120, 12000):
            items[1]["audio"] = np.zeros(count)
            with self.assertRaisesRegex(ValueError, "No measurable"):
                timeline(items, None, 24, smooth_join=True)

    def test_smooth_candidate_review_cache_and_frozen_timing(self):
        with (
            patch("production.require_caption_text"),
            patch(
                "render.make_voice", return_value=(self.clips(), self.process)
            ) as synth,
        ):
            legacy = self.freeze()
            smooth = self.freeze(voice_join=SMOOTH_JOIN)
            self.assertNotEqual(legacy["wave"], smooth["wave"])
            self.assertEqual(self.freeze(voice_join=SMOOTH_JOIN), smooth)
            self.assertEqual(synth.call_count, 2)
            review = smooth["voice_review"]
            with self.assertRaisesRegex(ValueError, "Listen to the dry candidate"):
                self.freeze(voice_review=review)
            report = read_json(review)
            report.update(
                listening="passed_1x", reviewer="Fixture", note="Fixture only"
            )
            atomic_json(review, report)
            receipt = self.freeze(voice_review=review)
            self.assertEqual(receipt["processing_identity"]["voice_join"], SMOOTH_JOIN)
            config = read_json(self.root / "audio/voice-config.json")
            _, wave, _, cues, *_ = load_final(
                {**self.project, "voice": config}, self.root
            )
            self.assertEqual(len(wave), receipt["samples"])
            self.assertEqual(
                cues[-1]["end_frame"], read_json(smooth["cues"])[-1]["end_frame"]
            )
            self.assertEqual(synth.call_count, 2)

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
            result = self.freeze(voice_review=review_path, voice_join=SMOOTH_JOIN)
            self.assertNotIn("voice_join", result["processing_identity"])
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
        _, joined, _, measured = timeline(
            [item, self.clips()[0]], None, 24, smooth_join=True
        )
        np.testing.assert_array_equal(joined[:24000], voice[2400:26400])
        self.assertEqual(
            (measured[0]["speech_end"], measured[1]["start"]), (0.375, 0.5)
        )
        report["cues"][1]["start_sample"] = 8000
        atomic_json(path, report)
        with self.assertRaisesRegex(ValueError, "positive, ordered"):
            load_group(path, self.project, self.process)
        report["spoken"][1] = "变更后的词。"
        atomic_json(path, report)
        with self.assertRaisesRegex(ValueError, "differs from the locked wording"):
            load_group(path, self.project, self.process)
