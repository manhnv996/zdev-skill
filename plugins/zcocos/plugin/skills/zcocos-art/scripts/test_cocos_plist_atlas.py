from pathlib import Path
import textwrap
import pytest
import cocos_plist_atlas as atlas

PIL = pytest.importorskip("PIL")
from PIL import Image


# ── path mapping (shared contract with Step 04 + Step 05) ─────────────────────

def test_extracted_assets_relpath_nested():
    assert atlas.extracted_assets_relpath(
        "features/cs/texture/pack_cs.plist", "img_a.png"
    ) == "features/cs/texture/pack_cs/img_a.png"


def test_extracted_assets_relpath_strips_res_and_slash():
    assert atlas.extracted_assets_relpath(
        "/res/ui/pack.plist", "btn.png"
    ) == "ui/pack/btn.png"


def test_extracted_dir_relpath_toplevel():
    assert atlas.extracted_dir_relpath("pack.plist") == "pack"


def test_safe_stem_sanitizes():
    assert atlas.safe_stem("img a.png") == "img_a"
    assert atlas.safe_stem("a/b/c.png") == "c"


# ── extraction ────────────────────────────────────────────────────────────────

def _orig_frame() -> Image.Image:
    """4×2 image with distinct corners so orientation is verifiable."""
    im = Image.new("RGB", (4, 2))
    im.putpixel((0, 0), (255, 0, 0))   # TL red
    im.putpixel((3, 0), (0, 255, 0))   # TR green
    im.putpixel((0, 1), (0, 0, 255))   # BL blue
    im.putpixel((3, 1), (255, 255, 255))  # BR white
    return im


def _write_plist(path: Path, frames: list):
    """frames: list of (name, x, y, w, h, rotated)."""
    body = ""
    for name, x, y, w, h, rot in frames:
        body += textwrap.dedent(f"""\
            <key>{name}</key>
            <dict>
              <key>frame</key><string>{{{{{x},{y}}},{{{w},{h}}}}}</string>
              <key>rotated</key><{'true' if rot else 'false'}/>
              <key>sourceSize</key><string>{{{w},{h}}}</string>
            </dict>
        """)
    path.write_text(
        '<?xml version="1.0"?><plist version="1.0"><dict>'
        f'<key>frames</key><dict>{body}</dict>'
        '<key>metadata</key><dict></dict></dict></plist>')


def test_extract_non_rotated_preserves_image(tmp_path):
    orig = _orig_frame()
    sheet = Image.new("RGB", (16, 16))
    sheet.paste(orig, (1, 1))
    sheet.save(tmp_path / "pack.png")
    _write_plist(tmp_path / "pack.plist", [("a.png", 1, 1, 4, 2, False)])

    out = atlas.extract_atlas(tmp_path / "pack.plist", tmp_path / "out")
    assert [p.name for p in out] == ["a.png"]
    got = Image.open(out[0])
    assert got.size == (4, 2)
    assert got.tobytes() == orig.tobytes()


def test_extract_rotated_restores_orientation(tmp_path):
    orig = _orig_frame()                              # 4×2
    packed = orig.transpose(Image.Transpose.ROTATE_270)  # TexturePacker stores 90° CW → 2×4
    assert packed.size == (2, 4)
    sheet = Image.new("RGB", (16, 16))
    sheet.paste(packed, (1, 1))
    sheet.save(tmp_path / "pack.png")
    # plist {w,h} = original size (4,2); rotated=true → crop swapped (h,w) then CCW
    _write_plist(tmp_path / "pack.plist", [("g.png", 1, 1, 4, 2, True)])

    out = atlas.extract_atlas(tmp_path / "pack.plist", tmp_path / "out")
    got = Image.open(out[0])
    assert got.size == (4, 2)
    assert got.tobytes() == orig.tobytes()


def test_extract_missing_png_returns_empty(tmp_path):
    _write_plist(tmp_path / "pack.plist", [("a.png", 0, 0, 4, 2, False)])
    assert atlas.extract_atlas(tmp_path / "pack.plist", tmp_path / "out") == []
