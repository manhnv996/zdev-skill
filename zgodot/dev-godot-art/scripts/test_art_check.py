"""python -B -m unittest test_art_check (chạy trong folder scripts)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

import art_check

G, T = 1.2, (90, 40)


def sprite(size, color, rim):
    im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=12, fill=color, outline=rim, width=6)
    d.ellipse((size[0] // 4, size[1] // 4, size[0] // 2, size[1] // 2), fill=rim)
    return im


def bg(size, seed):
    im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    for i in range(0, size[0], 40):
        d.rectangle((i, 0, i + 20, size[1]), fill=(30 + seed, 40, 60 + (i % 80)))
    return im


class ArtCheckTest(unittest.TestCase):
    def build(self, root):
        gui = root / "GUI_01_Main"; gui.mkdir()
        sprite((120, 80), (150, 30, 50), (240, 200, 90)).save(gui / "dm_panel.png")
        sprite((90, 40), (40, 180, 70), (250, 250, 250)).save(gui / "dm_btn_ok.png")
        sprite((50, 50), (230, 170, 20), (90, 40, 10)).save(gui / "dm_icon.png")
        layers = [{"asset": "dm_panel.png", "box": [40, 30, 460, 270], "nine": True},
                  {"asset": "dm_btn_ok.png", "box": [180, 200, 320, 250]},
                  {"asset": "dm_icon.png", "box": [80, 70, 160, 150]}]
        texts = [{"text": "Nhận", "x": 250, "y": 225, "size": 18}]
        assets = [{"id": "dm_panel", "files": ["dm_panel.png"], "nine_slice": {"l": 20, "r": 20, "t": 20, "b": 20}},
                  {"id": "dm_btn_ok", "files": ["dm_btn_ok.png"], "nine_slice": None},
                  {"id": "dm_icon", "files": ["dm_icon.png"], "nine_slice": None}]
        (gui / "gui_manifest.json").write_text(json.dumps({"gui": "GUI_01", "assets": assets, "texts": texts,
            "recompose": {"state": "default", "canvas": [500, 300], "layers": layers}}), encoding="utf-8")
        ref = bg((500, 300), 0).convert("RGBA")
        nines = {a["files"][0]: a["nine_slice"] for a in assets}
        for L in layers:
            im, (x, y) = art_check.render(L, gui / L["asset"], nines)
            ref.alpha_composite(im, (x, y))
        ImageDraw.Draw(ref).text((235, 215), "Nhận", fill="white")
        ref.convert("RGB").save(gui / "_preview_recomposed.png")
        return gui, layers, nines

    def shot(self, root, gui, layers, nines, name, change=None):
        """Màn game: các layer vẽ ở tỉ lệ G, dời T trên nền khác; change(asset, im, pos) đổi một layer."""
        out = bg((820, 460), 50).convert("RGBA")
        for L in layers:
            im, (x, y) = art_check.render(L, gui / L["asset"], nines)
            im = im.resize((round(im.width * G), round(im.height * G)), Image.LANCZOS)
            pos = (round(x * G + T[0]), round(y * G + T[1]))
            if change:
                im, pos = change(L["asset"], im, pos)
            if im is not None:
                out.alpha_composite(im, pos)
        p = root / name
        out.convert("RGB").save(p)
        return p

    def run_check(self, gui, shot):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = art_check.main(["--gui", str(gui), "--shot", str(shot)])
        return code, buf.getvalue()

    def test_matching_screen_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gui, layers, nines = self.build(root)
            code, log = self.run_check(gui, self.shot(root, gui, layers, nines, "ok.png"))
            self.assertEqual(code, 0, log)
            self.assertIn("ART OK ok.png: 3 layer khớp", log)
            self.assertTrue((root / "ok_art.png").exists())

    def test_moved_icon_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gui, layers, nines = self.build(root)
            move = lambda a, im, p: (im, (p[0] + 22, p[1])) if a == "dm_icon.png" else (im, p)
            code, log = self.run_check(gui, self.shot(root, gui, layers, nines, "moved.png", move))
            self.assertEqual(code, 1)
            self.assertIn("#3 dm_icon.png: lệch", log)

    def test_missing_button_and_recoloured_panel_are_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gui, layers, nines = self.build(root)
            drop = lambda a, im, p: (None, p) if a == "dm_btn_ok.png" else (im, p)
            code, log = self.run_check(gui, self.shot(root, gui, layers, nines, "missing.png", drop))
            self.assertEqual(code, 1)
            self.assertIn("#2 dm_btn_ok.png: không khớp", log)

            def blue(a, im, p):
                if a != "dm_panel.png":
                    return im, p
                r, g, b, al = im.split()
                return Image.merge("RGBA", (b, g, r, al)), p
            code, log = self.run_check(gui, self.shot(root, gui, layers, nines, "blue.png", blue))
            self.assertEqual(code, 1)
            self.assertIn("dm_panel.png: không khớp", log)

    def test_resized_icon_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gui, layers, nines = self.build(root)

            def grow(a, im, p):
                if a != "dm_icon.png":
                    return im, p
                big = im.resize((round(im.width * 1.1), round(im.height * 1.1)), Image.LANCZOS)
                return big, (p[0] - (big.width - im.width) // 2, p[1] - (big.height - im.height) // 2)
            code, log = self.run_check(gui, self.shot(root, gui, layers, nines, "big.png", grow))
            self.assertEqual(code, 1)
            self.assertIn("#3 dm_icon.png: sai cỡ x1.10", log)

    def test_close_button_kept_at_the_screen_edge_passes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gui, layers, nines = self.build(root)
            # Màn rộng hơn khung art: nút bám mép phải giữ khoảng cách tới mép như art, không theo phần giữa.
            right = lambda a, im, p: (im, (820 - round((500 - 380) * G), p[1])) if a == "dm_icon.png" else (im, p)
            layers[2]["box"] = [380, 70, 460, 150]
            man = json.loads((gui / "gui_manifest.json").read_text(encoding="utf-8")); man["recompose"]["layers"] = layers
            (gui / "gui_manifest.json").write_text(json.dumps(man), encoding="utf-8")
            ref = bg((500, 300), 0).convert("RGBA")
            for L in layers:
                im, (x, y) = art_check.render(L, gui / L["asset"], nines)
                ref.alpha_composite(im, (x, y))
            ref.convert("RGB").save(gui / "_preview_recomposed.png")
            code, log = self.run_check(gui, self.shot(root, gui, layers, nines, "edge.png", right))
            self.assertEqual(code, 0, log)

    def test_handoff_without_positions_is_not_checked(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); gui, layers, nines = self.build(root)
            shot = self.shot(root, gui, layers, nines, "ok.png")
            man = json.loads((gui / "gui_manifest.json").read_text(encoding="utf-8")); del man["recompose"]
            (gui / "gui_manifest.json").write_text(json.dumps(man), encoding="utf-8")
            code, log = self.run_check(gui, shot)
            self.assertEqual(code, 1)
            self.assertIn("ART CHƯA KIỂM GUI_01_Main", log)


if __name__ == "__main__":
    unittest.main()
