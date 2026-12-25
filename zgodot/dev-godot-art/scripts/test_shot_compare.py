"""python -B -m unittest test_shot_compare (chạy trong folder scripts)."""
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

import shot_compare


class ShotCompareTest(unittest.TestCase):
    def test_bbox_reports_transparent_padding(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "glow.png"
            im = Image.new("RGBA", (100, 60), (0, 0, 0, 0))
            ImageDraw.Draw(im).rectangle((10, 5, 79, 49), fill=(200, 100, 50, 255))
            im.save(path)
            canvas, loose, solid = shot_compare.bbox(path)
            self.assertEqual(canvas, (100, 60))
            self.assertEqual(loose, (10, 5, 80, 50))
            self.assertEqual(solid, (10, 5, 80, 50))

    def test_bbox_fully_transparent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.png"
            Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(path)
            self.assertIsNone(shot_compare.bbox(path)[1])

    def test_scale_from_spans(self):
        self.assertAlmostEqual(shot_compare.scale((100, 500), (90, 540)), 1.125)

    def test_pair_stacks_both_crops_zoomed(self):
        with tempfile.TemporaryDirectory() as tmp:
            mock = Path(tmp) / "mock.png"
            shot = Path(tmp) / "shot.png"
            out = Path(tmp) / "cmp.png"
            Image.new("RGB", (400, 300), (10, 20, 30)).save(mock)
            Image.new("RGB", (450, 340), (40, 50, 60)).save(shot)
            size = shot_compare.pair(mock, (100, 100, 200, 140), shot, (112, 112, 225, 157), out, zoom=2, grid=10)
            self.assertEqual(size, (113, 45))
            with Image.open(out) as got:
                self.assertEqual(got.size, (113 * 2, (45 * 2 + 18) * 2 + 4))


if __name__ == "__main__":
    unittest.main()
