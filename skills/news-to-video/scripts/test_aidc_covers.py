"""Verify the standalone daily cover assets at the delivery and thumbnail sizes."""

from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

import aidc_covers as covers


class DailyCoverTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name) / "covers"

    def test_no_historical_output(self):
        with self.assertRaisesRegex(ValueError, "2026-12-30"):
            covers.render_covers(
                date(2026, 12, 29), "项目定标", "拟购股权", self.output
            )
        self.assertFalse(self.output.exists())

    def test_invalid_copy_does_not_create_partial_output(self):
        for title in (
            "",
            "未签约",
            "海外数据中心拟扩建",
            "项目\n中标",
            "项目 中标",
            "拟入股🗺",
        ):
            with self.subTest(title=title):
                with self.assertRaises(ValueError):
                    covers.render_covers(
                        covers.EFFECTIVE_DATE, "项目定标", title, self.output
                    )
                self.assertFalse(self.output.exists())

    def test_dual_layout_and_preview(self):
        paths = covers.render_covers(
            covers.EFFECTIVE_DATE, "液冷招标", "得州算力园拟扩建", self.output
        )
        self.assertEqual(set(paths), {"16x9", "9x16", "preview"})
        for key, size in (("16x9", (1920, 1080)), ("9x16", (1080, 1920))):
            self.assertEqual(paths[key].name, f"AIDC-20261230-cover-{key}.png")
            with Image.open(paths[key]) as image:
                self.assertEqual(image.size, size)
                pixels = np.asarray(image).astype(int)
                # Both headline areas must contain bright strokes with the right colour.
                for row, center in enumerate(covers.LAYOUTS[key][2]):
                    line = pixels[center - 70 : center + 70]
                    self.assertGreater((line.min(axis=2) > 200).sum(), 1500)
                    tone = line[:, :, 2] - line[:, :, 0]
                    self.assertGreater(
                        ((tone if row == 0 else -tone) > 100).sum(), 1000
                    )
                tiny = image.resize(
                    (160, 90) if key == "16x9" else (114, 203), covers.RESAMPLE
                )
                if key == "9x16":
                    tiny = tiny.crop((0, 44, 114, 158))
                # The time badge must not cover any bright headline pixels.
                badge = np.asarray(tiny)[-19:-3, -41:-3]
                self.assertLess(badge.min(axis=2).max(), 180)
        with Image.open(paths["preview"]) as preview:
            self.assertEqual(preview.size, (790, 265))
            preview.load()
