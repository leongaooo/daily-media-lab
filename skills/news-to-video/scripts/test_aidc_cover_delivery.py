"""Exercise cover eligibility and the production handoff without encoding media."""

from datetime import date
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import aidc_cover_delivery as delivery
import episode
from production_contract import read_editorial
from test_daily_editorial import plan
from test_episode import package


class CoverDeliveryTests(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.root = Path(space.name)
        self.manifest = self.root / "episode.json"
        self.receipt = self.root / "production-receipt.json"
        self.output = self.root / "covers"
        self.video = self.root / "video.mp4"
        self.video.write_bytes(b"identity fixture only")
        self.editorial = plan()
        self.editorial["publish_date"] = "2026-12-30"

    def register(self, *, mode="new", confirmed=False, domain="idc"):
        source = package(domain, "domestic")
        source["news"].extend(package(domain, "international")["news"])
        for item, region in zip(source["news"], ("domestic", "international")):
            if domain == "idc":
                item["event_geography"] = {
                    "region": region,
                    "evidence_id": item["evidence"][0]["evidence_id"],
                }
        self.editorial["editorial_package_ids"] = [source["package_id"]]
        self.editorial["evidence_ids"] = ["domestic-e1", "international-e1"]
        plan_path = self.root / "plan.json"
        source_path = self.root / "source.json"
        episode.atomic_json(plan_path, self.editorial)
        episode.atomic_json(source_path, source)
        draft = self.root / "draft.json"
        if confirmed:
            draft.write_text("Already approved", encoding="utf-8")
        episode.create_episode(
            self.manifest,
            self.editorial["episode_id"],
            "Synthetic programme",
            [source_path],
            editorial_plan=plan_path,
            confirmed_script=draft if confirmed else None,
        )
        if not confirmed:
            paragraphs = [item["paragraphs"][0] for item in source["news"]]
            episode.draft_episode(self.manifest, 1, paragraphs, draft)
            episode.record_stage(self.manifest, 2, "editorial_locked", [draft], ["ok"])
        editorial = read_editorial(self.manifest)
        receipt = {
            "schema_version": 1,
            "kind": "production_delivery",
            "mode": mode,
            **editorial.binding(),
            "draft": editorial.episode.get("draft"),
            "artifacts": {"video.mp4": episode.file_identity(self.video)},
        }
        episode.atomic_json(self.receipt, receipt)

    def prepare(self, label="AIDC", overseas=None):
        return delivery.prepare_covers(
            self.manifest, self.receipt, label, "智算项目定标", overseas, self.output
        )

    def test_real_plan_date_and_separate_titles_reach_renderer(self):
        self.register()
        with patch.object(delivery, "render_covers") as render:
            self.assertIs(self.prepare(overseas="拟入股能源商"), render.return_value)
        render.assert_called_once_with(
            date(2026, 12, 30), "智算项目定标", "拟入股能源商", self.output
        )

    def test_previous_day_skips_without_requiring_titles(self):
        self.editorial["publish_date"] = "2026-12-29"
        self.register()
        self.assertEqual(self.prepare(), {})
        self.assertFalse(self.output.exists())

    def test_idc_column_skips_and_aidc_requires_both_titles(self):
        self.register()
        self.assertEqual(self.prepare(label="IDC"), {})
        with self.assertRaisesRegex(ValueError, "国内和海外"):
            self.prepare()

    def test_revalidation_skips(self):
        self.register(mode="revalidate")
        self.assertEqual(self.prepare(), {})

    def test_confirmed_script_skips(self):
        self.register(confirmed=True)
        self.assertEqual(self.prepare(), {})

    def test_single_topic_skips(self):
        self.editorial["topic_decision"] = {
            "source": "user_requested",
            "scope": "single_topic",
            "reason": "Requested by user",
        }
        self.register()
        self.assertEqual(self.prepare(), {})

    def test_other_domain_skips(self):
        self.register(domain="web3")
        self.assertEqual(self.prepare(), {})

    def test_wrong_programme_receipt_is_rejected(self):
        self.register()
        receipt = episode.read_json(self.receipt)
        receipt["episode"]["episode_id"] = "other-episode"
        episode.atomic_json(self.receipt, receipt)
        with self.assertRaisesRegex(ValueError, "本期正式回执"):
            self.prepare(overseas="拟入股能源商")

    def test_changed_video_is_rejected_before_rendering(self):
        self.register()
        self.video.write_bytes(b"different media")
        with self.assertRaisesRegex(ValueError, "identity changed"):
            self.prepare(overseas="拟入股能源商")
