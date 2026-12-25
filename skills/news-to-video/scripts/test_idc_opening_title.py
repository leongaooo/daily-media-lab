"""Opening-card routing and safe layout for synthetic IDC episodes."""

import argparse
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import ImageChops, ImageFont

import episode
import idc_dual_region_opening as dual
import render_idc_opening_title as opening
from test_daily_editorial import plan
from test_episode import package


class OpeningRouteTests(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.root = Path(space.name)

    def create_episode(self, date, *, confirmed=False, single=False, domain="idc"):
        paths, keys, evidence = [], [], []
        for region in ("domestic", "international"):
            source = package(domain=domain, prefix=region)
            item = source["news"][0]
            evidence_id = item["evidence"][0]["evidence_id"]
            if domain == "idc":
                item["event_geography"] = {"region": region, "evidence_id": evidence_id}
            path = self.root / f"{region}.json"
            episode.atomic_json(path, source)
            paths.append(path)
            keys.append(source["package_id"])
            evidence.append(evidence_id)
        editorial = plan()
        editorial.update(
            publish_date=date, editorial_package_ids=keys, evidence_ids=evidence
        )
        if single:
            editorial["topic_decision"] = {
                "source": "user_requested",
                "scope": "single_topic",
                "reason": "Fixture",
            }
        editorial_path = self.root / "plan.json"
        episode.atomic_json(editorial_path, editorial)
        manifest = self.root / "episode.json"
        confirmed_path = None
        if confirmed:
            confirmed_path = self.root / "confirmed.txt"
            confirmed_path.write_text("Confirmed narration", encoding="utf-8")
        episode.create_episode(
            manifest,
            editorial["episode_id"],
            "Synthetic test",
            paths,
            confirmed_script=confirmed_path,
            editorial_plan=editorial_path,
        )
        return manifest

    def arguments(self, manifest=None, dual_mode=False):
        return argparse.Namespace(
            episode=manifest,
            font="normal.ttf",
            bold_font="bold.ttf",
            label=None,
            title=None if dual_mode else "Single news",
            subtitle=None if dual_mode else "Legacy title",
            domestic_title="Cooling tender" if dual_mode else None,
            international_title="Campus lease" if dual_mode else None,
            domestic_art="cooling" if dual_mode else None,
            international_art="campus" if dual_mode else None,
        )

    def test_effective_date_selects_dark_dual_region(self):
        args = self.arguments(self.create_episode("2026-12-26"), dual_mode=True)
        with patch.object(dual, "render") as draw:
            self.assertIs(opening.render_opening(args), draw.return_value)
        draw.assert_called_once_with(
            "Cooling tender",
            "Campus lease",
            "normal.ttf",
            "bold.ttf",
            brand="AIDC",
            domestic_art="cooling",
            international_art="campus",
        )

    def test_effective_date_rejects_legacy_inputs_for_routine_idc(self):
        args = self.arguments(self.create_episode("2026-12-26"))
        with self.assertRaisesRegex(ValueError, "需要国内与国外标题"):
            opening.render_opening(args)

    def test_both_headlines_are_required(self):
        args = self.arguments(self.create_episode("2026-12-26"), dual_mode=True)
        args.international_title = None
        with self.assertRaisesRegex(ValueError, "需要国内与国外标题"):
            opening.render_opening(args)

    def test_prior_episode_keeps_single_title(self):
        args = self.arguments(self.create_episode("2026-12-25"))
        with patch.object(opening, "render") as draw:
            self.assertIs(opening.render_opening(args), draw.return_value)
        draw.assert_called_once_with(
            "Single news", "Legacy title", "IDC 资讯", "normal.ttf", "bold.ttf"
        )

    def test_single_topic_keeps_existing_layout(self):
        args = self.arguments(self.create_episode("2026-12-26", single=True))
        with patch.object(opening, "render") as draw:
            self.assertIs(opening.render_opening(args), draw.return_value)

    def test_confirmed_script_keeps_existing_layout(self):
        args = self.arguments(self.create_episode("2026-12-26", confirmed=True))
        with patch.object(opening, "render") as draw:
            self.assertIs(opening.render_opening(args), draw.return_value)

    def test_other_domains_keep_existing_layout(self):
        args = self.arguments(self.create_episode("2026-12-26", domain="web3"))
        with patch.object(opening, "render") as draw:
            self.assertIs(opening.render_opening(args), draw.return_value)

    def test_legacy_cli_still_works_without_episode(self):
        with patch.object(opening, "render") as draw:
            self.assertIs(opening.render_opening(self.arguments()), draw.return_value)
        with self.assertRaisesRegex(ValueError, "节目清单"):
            opening.render_opening(self.arguments(dual_mode=True))


class OpeningLayoutTests(unittest.TestCase):
    def setUp(self):
        # The logic tests use Pillow's bundled font. Inspect Chinese glyphs on an actual frame separately.
        fonts = {size: ImageFont.load_default(size) for size in (34, 35, 60, 86)}
        font_patch = patch.object(
            ImageFont, "truetype", side_effect=lambda _, size: fonts[size]
        )
        self.addCleanup(font_patch.stop)
        font_patch.start()

    def test_two_bands_and_clean_caption_lane(self):
        frame = dual.render(
            "Tender",
            "Lease",
            "regular",
            "bold",
            domestic_art="cooling",
            international_art="campus",
        )
        self.assertEqual(frame.size, (1920, 1080))
        self.assertEqual(frame.getpixel((137, 320)), (151, 241, 244))
        self.assertEqual(frame.getpixel((137, 645)), (248, 196, 129))
        lane = (0, 904, 1920, 1080)
        reference = dual._background().convert("RGB").crop(lane)
        self.assertIsNone(ImageChops.difference(frame.crop(lane), reference).getbbox())

    def test_long_title_is_rejected_at_the_approved_size(self):
        with self.assertRaisesRegex(ValueError, "国内标题超出单行宽度"):
            dual.render("Wide headline " * 25, "Lease", "regular", "bold")

    def test_unrecognized_motif_has_explicit_error(self):
        with self.assertRaisesRegex(ValueError, "国外示意图类型无效"):
            dual.render(
                "Tender", "Lease", "regular", "bold", international_art="unknown"
            )
