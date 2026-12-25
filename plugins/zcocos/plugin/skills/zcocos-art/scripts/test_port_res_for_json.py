from pathlib import Path
import json as _json
import pytest
import port_res_for_json as prj


def _scene(children):
    return {"Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData",
        "Children": children}}}}


def test_collect_categorizes_refs():
    data = _scene([
        {"ctype": "ImageViewObjectData", "FileData": {"Path": "tex/a.png"}},
        {"ctype": "ButtonObjectData",
         "NormalFileData": {"Path": "ui/btn_n.png"},
         "PressedFileData": {"Path": "ui/btn_p.jpg"}},
        {"ctype": "TextObjectData", "FontResource": {"Path": "fonts/main.fnt"}},
        {"ctype": "SpriteObjectData", "FileData": {"Path": "atlas/sheet.plist"}},
        {"ctype": "ProjectNodeObjectData", "FileData": {"Path": "ui/sub.json"}},
    ])
    refs = prj.collect_refs(data)
    assert refs.images == {"tex/a.png", "ui/btn_n.png", "ui/btn_p.jpg"}
    assert refs.fonts == {"fonts/main.fnt"}
    assert refs.plists == {"atlas/sheet.plist"}
    assert refs.scene_deps == {"ui/sub.json"}


def test_fix_bmfont_color_flags_rewrites_outline_encoded():
    src = ('common lineHeight=118 base=26 alphaChnl=1 redChnl=0 greenChnl=0 blueChnl=0\n'
           'char id=48 x=0 y=0 width=10 height=10 chnl=0 letter="0"\n')
    out = prj._fix_bmfont_color_flags(src)
    assert 'alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4' in out
    assert ' chnl=15 ' in out
    assert 'chnl=0' not in out


def test_fix_bmfont_color_flags_leaves_normal_font():
    src = ('common lineHeight=64 alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4\n'
           'char id=48 x=0 y=0 width=10 height=10 chnl=15 letter="0"\n')
    assert prj._fix_bmfont_color_flags(src) == src


def test_port_font_fnt_rewrites_color_flags(tmp_path):
    cocos, godot = _roots(tmp_path)
    fdir = cocos / "res" / "fonts"
    fdir.mkdir(parents=True)
    (fdir / "c.fnt").write_text(
        'common lineHeight=118 alphaChnl=1 redChnl=0 greenChnl=0 blueChnl=0\n'
        'char id=48 x=0 y=0 width=10 height=10 chnl=0 letter="0"\n')
    prj.port_font("fonts/c.fnt", cocos, godot)
    out = (godot / "assets" / "fonts" / "c.fnt").read_text()
    assert 'alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4' in out
    assert 'chnl=0' not in out


def test_port_all_reads_utf8_json(tmp_path):
    # CocosStudio JSON is UTF-8; must not be read with the platform default (cp1252).
    cocos, godot = _roots(tmp_path)
    img = cocos / "res" / "tex" / "a.png"
    img.parent.mkdir(parents=True)
    img.write_bytes(b"\x89PNG\r\n")
    data = _scene([{"ctype": "ImageViewObjectData", "FileData": {"Path": "tex/a.png"}}])
    data["Content"]["Content"]["ObjectData"]["Name"] = "Привет 名前"  # non-cp1252 bytes
    j = cocos / "node.json"
    j.write_text(_json.dumps(data, ensure_ascii=False), encoding="utf-8")
    manifest = prj.port_all(str(j), cocos, godot)   # must not raise UnicodeDecodeError
    assert manifest["images"] == ["assets/tex/a.png"]


def test_collect_detects_loadingbar_image():
    # ccui.LoadingBar stores its fill texture in ImageFileData, not FileData.
    data = _scene([
        {"ctype": "LoadingBarObjectData", "ImageFileData": {"Path": "tex/bar.png"}},
    ])
    refs = prj.collect_refs(data)
    assert "tex/bar.png" in refs.images


def test_collect_detects_bmfont_file():
    # BMFont labels carry the .fnt under LabelBMFontFile_CNB, not FontResource.
    data = _scene([
        {"ctype": "TextBMFontObjectData",
         "LabelBMFontFile_CNB": {"Path": "fonts/font_cs_result.fnt"}},
    ])
    refs = prj.collect_refs(data)
    assert refs.fonts == {"fonts/font_cs_result.fnt"}


def test_collect_recurses_nested_children():
    data = _scene([
        {"ctype": "SingleNodeObjectData", "Children": [
            {"ctype": "ImageViewObjectData", "FileData": {"Path": "deep/x.png"}}]}])
    refs = prj.collect_refs(data)
    assert refs.images == {"deep/x.png"}


def test_collect_strips_leading_res_and_slash():
    data = _scene([
        {"ctype": "ImageViewObjectData", "FileData": {"Path": "res/tex/a.png"}},
        {"ctype": "ImageViewObjectData", "FileData": {"Path": "/tex/b.png"}}])
    refs = prj.collect_refs(data)
    assert refs.images == {"tex/a.png", "tex/b.png"}


def _roots(tmp_path):
    cocos = tmp_path / "cocos"
    godot = tmp_path / "client"
    (cocos / "res").mkdir(parents=True)
    return cocos, godot


def test_port_image_mirrors_path(tmp_path):
    cocos, godot = _roots(tmp_path)
    src = cocos / "res" / "tex" / "a.png"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"\x89PNG\r\n\x1a\n")
    dst = prj.port_image("tex/a.png", cocos, godot)
    assert dst == godot / "assets" / "tex" / "a.png"
    assert dst.exists()


def test_port_image_fixes_wrong_extension(tmp_path):
    cocos, godot = _roots(tmp_path)
    src = cocos / "res" / "tex" / "b.jpg"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"\x89PNG\r\n\x1a\n")
    dst = prj.port_image("tex/b.jpg", cocos, godot)
    assert dst == godot / "assets" / "tex" / "b.png"
    assert dst.exists()


def test_port_image_missing_source_returns_none(tmp_path):
    cocos, godot = _roots(tmp_path)
    assert prj.port_image("tex/missing.png", cocos, godot) is None


def test_parse_fnt_pages_text_format(tmp_path):
    fnt = tmp_path / "main.fnt"
    fnt.write_text(
        'info face="Main"\n'
        'page id=0 file="main_0.png"\n'
        'page id=1 file="main_1.png"\n')
    assert prj.parse_fnt_pages(fnt) == ["main_0.png", "main_1.png"]


def test_parse_fnt_pages_xml_format(tmp_path):
    fnt = tmp_path / "x.fnt"
    fnt.write_text('<font><pages><page id="0" file="x_0.png"/></pages></font>')
    assert prj.parse_fnt_pages(fnt) == ["x_0.png"]


def test_port_font_ttf_lowercases_ext(tmp_path):
    cocos, godot = _roots(tmp_path)
    src = cocos / "res" / "fonts" / "Main.TTF"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"ttfdata")
    out = prj.port_font("fonts/Main.TTF", cocos, godot)
    assert out == [godot / "assets" / "fonts" / "Main.ttf"]
    assert out[0].exists()


def test_port_font_fnt_copies_fnt_and_pages(tmp_path):
    cocos, godot = _roots(tmp_path)
    fdir = cocos / "res" / "fonts"
    fdir.mkdir(parents=True)
    (fdir / "bm.fnt").write_text('page id=0 file="bm_0.png"\n')
    (fdir / "bm_0.png").write_bytes(b"\x89PNG\r\n")
    out = prj.port_font("fonts/bm.fnt", cocos, godot)
    assert godot / "assets" / "fonts" / "bm.fnt" in out
    assert godot / "assets" / "fonts" / "bm_0.png" in out
    assert (godot / "assets" / "fonts" / "bm.fnt").exists()
    assert (godot / "assets" / "fonts" / "bm_0.png").exists()


def test_port_plist_copies_plist_and_png(tmp_path):
    cocos, godot = _roots(tmp_path)
    adir = cocos / "res" / "atlas"
    adir.mkdir(parents=True)
    (adir / "sheet.plist").write_text("<plist></plist>")
    (adir / "sheet.png").write_bytes(b"\x89PNG\r\n")
    out = prj.port_plist("atlas/sheet.plist", cocos, godot)
    assert godot / "assets" / "atlas" / "sheet.plist" in out
    assert godot / "assets" / "atlas" / "sheet.png" in out


def test_collect_detects_plist_subimage():
    data = _scene([
        {"ctype": "SpriteObjectData",
         "FileData": {"Type": "PlistSubImage", "Path": "frame_a.png",
                      "Plist": "tex/pack.plist"}},
        {"ctype": "SpriteObjectData",
         "FileData": {"Type": "PlistSubImage", "Path": "frame_b.png",
                      "Plist": "tex/pack.plist"}},
    ])
    refs = prj.collect_refs(data)
    # frame names are NOT treated as standalone images
    assert refs.images == set()
    assert refs.plist_frames == {"tex/pack.plist": {"frame_a.png", "frame_b.png"}}


def _make_atlas(cocos, name="tex/pack"):
    """Write a 1-frame atlas (.plist + .png) under cocos/res/. Requires Pillow."""
    from PIL import Image
    src = cocos / "res" / f"{name}.png"
    src.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (8, 8), (10, 20, 30)).save(src)
    (cocos / "res" / f"{name}.plist").write_text(
        '<?xml version="1.0"?><plist version="1.0"><dict>'
        '<key>frames</key><dict>'
        '<key>frame_a.png</key><dict>'
        '<key>frame</key><string>{{0,0},{4,2}}</string>'
        '<key>rotated</key><false/></dict>'
        '</dict><key>metadata</key><dict></dict></dict></plist>')


def test_port_all_extracts_atlas_frames(tmp_path):
    pytest.importorskip("PIL")
    cocos, godot = _roots(tmp_path)
    _make_atlas(cocos)
    data = _scene([
        {"ctype": "SpriteObjectData",
         "FileData": {"Type": "PlistSubImage", "Path": "frame_a.png",
                      "Plist": "tex/pack.plist"}},
    ])
    j = cocos / "node.json"
    j.write_text(_json.dumps(data))
    manifest = prj.port_all(str(j), cocos, godot)
    assert "assets/tex/pack/frame_a.png" in manifest["plists"]
    assert (godot / "assets" / "tex" / "pack" / "frame_a.png").exists()
    assert manifest["missing"] == []


def test_port_all_atlas_missing_goes_to_missing(tmp_path):
    cocos, godot = _roots(tmp_path)
    data = _scene([
        {"ctype": "SpriteObjectData",
         "FileData": {"Type": "PlistSubImage", "Path": "frame_a.png",
                      "Plist": "tex/gone.plist"}},
    ])
    j = cocos / "node.json"
    j.write_text(_json.dumps(data))
    manifest = prj.port_all(str(j), cocos, godot)
    assert manifest["missing"] == ["tex/gone.plist"]
    assert manifest["plists"] == []


def test_port_all_returns_manifest_and_dedups(tmp_path):
    cocos, godot = _roots(tmp_path)
    img = cocos / "res" / "tex" / "a.png"
    img.parent.mkdir(parents=True)
    img.write_bytes(b"\x89PNG\r\n")
    data = _scene([
        {"ctype": "ImageViewObjectData", "FileData": {"Path": "tex/a.png"}},
        {"ctype": "ImageViewObjectData", "FileData": {"Path": "tex/a.png"}},
    ])
    j = cocos / "node.json"
    j.write_text(_json.dumps(data))
    manifest = prj.port_all(str(j), cocos, godot)
    assert manifest["images"] == ["assets/tex/a.png"]
    assert manifest["missing"] == []
