import json
from pathlib import Path
import cocos_ui_to_tscn as conv


def _make_node_json(tmp_path: Path, tex_rel: str) -> Path:
    data = {
        "Type": "Scene",
        "Content": {"Content": {"ObjectData": {
            "Name": "root", "ctype": "SingleNodeObjectData",
            "Size": {"X": 100, "Y": 100},
            "Children": [{
                "Name": "img", "ctype": "ImageViewObjectData",
                "Size": {"X": 10, "Y": 10},
                "Position": {"X": 0, "Y": 0},
                "FileData": {"Path": tex_rel},
            }],
        }}},
    }
    p = tmp_path / "node.json"
    p.write_text(json.dumps(data))
    return p


def test_godot_root_resolves_existing_texture(tmp_path):
    godot = tmp_path / "client"
    (godot / "assets" / "tex").mkdir(parents=True)
    (godot / "assets" / "tex" / "x.png").write_bytes(b"\x89PNG\r\n")
    j = _make_node_json(tmp_path, "tex/x.png")
    out = tmp_path / "out.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    assert 'res://assets/tex/x.png' in text


def test_ext_fallback_jpg_to_png(tmp_path):
    godot = tmp_path / "client"
    (godot / "assets" / "tex").mkdir(parents=True)
    (godot / "assets" / "tex" / "x.png").write_bytes(b"\x89PNG\r\n")
    j = _make_node_json(tmp_path, "tex/x.jpg")
    out = tmp_path / "out.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    assert 'res://assets/tex/x.png' in text


def test_plist_subimage_resolves_to_extracted_png(tmp_path):
    # Step 04 already extracted the frame here:
    godot = tmp_path / "client"
    ext = godot / "assets" / "tex" / "pack" / "frame_a.png"
    ext.parent.mkdir(parents=True)
    ext.write_bytes(b"\x89PNG\r\n")
    data = {
        "Type": "Scene",
        "Content": {"Content": {"ObjectData": {
            "Name": "root", "ctype": "SingleNodeObjectData",
            "Size": {"X": 100, "Y": 100},
            "Children": [{
                "Name": "spr", "ctype": "SpriteObjectData",
                "Size": {"X": 10, "Y": 10}, "Position": {"X": 0, "Y": 0},
                "FileData": {"Type": "PlistSubImage", "Path": "frame_a.png",
                             "Plist": "tex/pack.plist"},
            }],
        }}},
    }
    j = tmp_path / "node.json"
    j.write_text(json.dumps(data))
    out = tmp_path / "out.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    assert 'res://assets/tex/pack/frame_a.png' in text
    # the raw frame name must NOT leak as a standalone asset
    assert 'res://assets/frame_a.png' not in text


def test_outline_label_keeps_font_color_in_label_settings(tmp_path):
    # A label with an outline gets a LabelSettings, which overrides theme_overrides.
    # The font color must be carried into LabelSettings or it renders default (white).
    godot = tmp_path / "client"
    (godot / "assets" / "fonts").mkdir(parents=True)
    (godot / "assets" / "fonts" / "f.ttf").write_bytes(b"ttf")
    data = {
        "Type": "Scene",
        "Content": {"Content": {"ObjectData": {
            "Name": "root", "ctype": "SingleNodeObjectData",
            "Size": {"X": 200, "Y": 100},
            "Children": [{
                "Name": "lb", "ctype": "TextObjectData",
                "Size": {"X": 120, "Y": 30}, "Position": {"X": 0, "Y": 0},
                "LabelText": "Hi", "FontSize": 24,
                "FontResource": {"Path": "fonts/f.ttf"},
                "CColor": {"R": 1, "G": 185, "B": 255, "A": 255},
                "OutlineEnabled": True,
                "OutlineColor": {"R": 53, "G": 53, "B": 184, "A": 255},
                "OutlineSize": 1,
            }],
        }}},
    }
    j = tmp_path / "node.json"
    j.write_text(json.dumps(data))
    out = tmp_path / "out.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    import re as _re
    ls = _re.search(r'\[sub_resource type="LabelSettings"[^\[]*', text).group(0)
    assert 'font_color = Color' in ls, f"LabelSettings must carry font_color, got:\n{ls}"


def _button_scene(scale9: bool, tex_rel: str):
    btn = {
        "Name": "btn", "ctype": "ButtonObjectData",
        "Size": {"X": 226, "Y": 76}, "Position": {"X": 0, "Y": 0},
        "NormalFileData": {"Path": tex_rel},
    }
    if scale9:
        btn.update({"Scale9Enable": True, "Scale9OriginX": 8, "Scale9OriginY": 11,
                    "Scale9Width": 7, "Scale9Height": 46})
    return {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 400, "Y": 200},
        "Children": [btn]}}}}


def test_scale9_button_uses_stylebox_nine_slice(tmp_path):
    import re as _re
    pytest = __import__("pytest")
    pytest.importorskip("PIL")
    from PIL import Image
    godot = tmp_path / "client"
    (godot / "assets" / "btn").mkdir(parents=True)
    Image.new("RGBA", (23, 68)).save(godot / "assets" / "btn" / "b.png")
    j = tmp_path / "node.json"
    j.write_text(json.dumps(_button_scene(True, "btn/b.png")))
    out = tmp_path / "out.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    assert 'type="Button"' in text and 'type="TextureButton"' not in text
    assert 'theme_override_styles/normal = SubResource' in text
    sb = _re.search(r'\[sub_resource type="StyleBoxTexture"[^\[]*', text).group(0)
    assert 'texture_margin_left = 8' in sb
    assert 'texture_margin_top = 11' in sb
    assert 'texture_margin_right = 8' in sb     # 23 - 8 - 7
    assert 'texture_margin_bottom = 11' in sb   # 68 - 11 - 46


def test_non_scale9_button_stays_texturebutton(tmp_path):
    godot = tmp_path / "client"
    (godot / "assets" / "btn").mkdir(parents=True)
    (godot / "assets" / "btn" / "b.png").write_bytes(b"\x89PNG\r\n")
    j = tmp_path / "node.json"
    j.write_text(json.dumps(_button_scene(False, "btn/b.png")))
    out = tmp_path / "out.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    assert 'type="TextureButton"' in text
    assert 'StyleBoxTexture' not in text


def _img_scene(ctype, props):
    child = {"Name": "im", "ctype": ctype, "Size": {"X": 200, "Y": 160},
             "Position": {"X": 0, "Y": 0}, "FileData": {"Path": "img/bg.png"}}
    child.update(props)
    return {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 400, "Y": 300},
        "Children": [child]}}}}


def _node_block(text, name):
    import re as _re
    return _re.search(r'\[node name="' + name + r'"[^\[]*', text).group(0)


def test_imageview_scale9_proper_ninepatch_margins(tmp_path):
    __import__("pytest").importorskip("PIL")
    from PIL import Image
    godot = tmp_path / "client"
    (godot / "assets" / "img").mkdir(parents=True)
    Image.new("RGBA", (100, 80)).save(godot / "assets" / "img" / "bg.png")
    # cap origin (10,5) center (70,60) on 100x80 → R = 100-10-70 = 20, B = 80-5-60 = 15
    data = _img_scene("ImageViewObjectData", {
        "Scale9Enable": True, "Scale9OriginX": 10, "Scale9OriginY": 5,
        "Scale9Width": 70, "Scale9Height": 60})
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    blk = _node_block(out.read_text(), "im")
    assert 'type="NinePatchRect"' in blk
    assert 'patch_margin_left = 10' in blk
    assert 'patch_margin_top = 5' in blk
    assert 'patch_margin_right = 20' in blk
    assert 'patch_margin_bottom = 15' in blk


def test_imageview_without_scale9_has_zero_margins(tmp_path):
    godot = tmp_path / "client"
    (godot / "assets" / "img").mkdir(parents=True)
    (godot / "assets" / "img" / "bg.png").write_bytes(b"\x89PNG\r\n")
    # Scale9 disabled but stale cap values present → must NOT 9-slice
    data = _img_scene("ImageViewObjectData", {
        "Scale9Enable": False, "Scale9OriginX": 264, "Scale9OriginY": 158})
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    blk = _node_block(out.read_text(), "im")
    assert 'patch_margin_left = 0' in blk
    assert 'patch_margin_right = 0' in blk


def test_flipx_emits_negative_scale_not_flip_h(tmp_path):
    # Cocos FlipX = negative scale (mirror around anchor), not a texture flip_h —
    # so it works on NinePatchRect and reverses rotation like Cocos.
    import re as _re
    godot = tmp_path / "client"
    (godot / "assets" / "img").mkdir(parents=True)
    (godot / "assets" / "img" / "bg.png").write_bytes(b"\x89PNG\r\n")
    data = _img_scene("ImageViewObjectData", {"FlipX": True})  # no Scale9Enable
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    blk = _node_block(out.read_text(), "im")
    assert 'type="NinePatchRect"' in blk    # stays NinePatchRect
    assert 'flip_h' not in blk              # not a texture flip
    assert _re.search(r'scale = Vector2\(-1', blk)   # FlipX → negative scale.x


def test_sprite_with_scale9_stays_texturerect(tmp_path):
    # cc.Sprite has no scale9; a stray Scale9Enable must NOT make it a NinePatchRect.
    godot = tmp_path / "client"
    (godot / "assets" / "img").mkdir(parents=True)
    (godot / "assets" / "img" / "bg.png").write_bytes(b"\x89PNG\r\n")
    data = _img_scene("SpriteObjectData", {"Scale9Enable": True,
                                           "Scale9OriginX": 10, "Scale9OriginY": 5})
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    blk = _node_block(out.read_text(), "im")
    assert 'type="TextureRect"' in blk
    assert 'NinePatchRect' not in blk
    assert 'patch_margin' not in blk


def test_multiline_label_escapes_newline_and_zeroes_line_spacing(tmp_path):
    godot = tmp_path / "client"
    (godot / "assets" / "fonts").mkdir(parents=True)
    (godot / "assets" / "fonts" / "f.ttf").write_bytes(b"ttf")
    data = {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 300, "Y": 200},
        "Children": [{
            "Name": "lb", "ctype": "TextObjectData",
            "Size": {"X": 194, "Y": 84}, "Position": {"X": 0, "Y": 0},
            "LabelText": "Return\nTo Lobby?", "FontSize": 42,
            "FontResource": {"Path": "fonts/f.ttf"},
        }]}}}}
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    # newline must be escaped (\n), not a literal newline inside the quoted value
    assert 'text = "Return\\nTo Lobby?"' in text
    assert "Return\nTo Lobby?" not in text          # no raw newline in the value
    # Godot's default line_spacing=3 leading is removed to match Cocos
    assert 'theme_override_constants/line_spacing = 0' in text


def test_singleline_label_has_no_line_spacing_override(tmp_path):
    godot = tmp_path / "client"
    (godot / "assets" / "fonts").mkdir(parents=True)
    (godot / "assets" / "fonts" / "f.ttf").write_bytes(b"ttf")
    data = {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 300, "Y": 100},
        "Children": [{
            "Name": "lb", "ctype": "TextObjectData",
            "Size": {"X": 194, "Y": 40}, "Position": {"X": 0, "Y": 0},
            "LabelText": "Single line", "FontSize": 42,
            "FontResource": {"Path": "fonts/f.ttf"},
        }]}}}}
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    assert 'line_spacing' not in out.read_text()


def _skew_scene(children_props):
    kids = []
    for i, p in enumerate(children_props):
        k = {"Name": f"lb{i}", "ctype": "TextObjectData", "LabelText": "x",
             "Size": {"X": 100, "Y": 30}, "Position": {"X": 0, "Y": 0}}
        k.update(p)
        kids.append(k)
    return {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 300, "Y": 300},
        "Children": kids}}}}


def test_skew_emits_shader_material_not_rotation(tmp_path):
    import re as _re
    data = _skew_scene([{"RotationSkewX": 10}])  # RotationSkewY absent → shear, not rotation
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder().build(str(j), str(out))
    text = out.read_text()
    assert '[sub_resource type="Shader"' in text
    assert '[sub_resource type="ShaderMaterial"' in text
    assert 'shader_parameter/shear_x = -0.173648' in text   # -sin(10°)
    blk = _re.search(r'\[node name="lb0"[^\[]*', text).group(0)
    assert 'material = SubResource(' in blk
    assert 'rotation = ' not in blk     # shear must NOT also rotate


def test_pure_rotation_no_shader_material(tmp_path):
    import re as _re
    data = _skew_scene([{"RotationSkewX": 15, "RotationSkewY": 15}])
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder().build(str(j), str(out))
    text = out.read_text()
    blk = _re.search(r'\[node name="lb0"[^\[]*', text).group(0)
    assert 'rotation = ' in blk
    assert 'material' not in blk
    assert 'Shader' not in text


def test_skew_shader_shared_across_nodes(tmp_path):
    data = _skew_scene([{"RotationSkewX": 10}, {"RotationSkewX": -20}])
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder().build(str(j), str(out))
    text = out.read_text()
    assert text.count('[sub_resource type="Shader"') == 1          # one shared shader
    assert text.count('[sub_resource type="ShaderMaterial"') == 2  # per-node material


def test_label_text_utf8_literal_not_unicode_escape(tmp_path):
    # Godot .tscn does NOT decode \uXXXX escapes — non-ASCII must be written as
    # literal UTF-8, else glyphs are dropped (json.dumps would escape "Đập" → only
    # the trailing ASCII survives in Godot).
    godot = tmp_path / "client"
    godot.mkdir()
    data = {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 100, "Y": 50},
        "Children": [{"Name": "lb", "ctype": "TextObjectData",
                      "Size": {"X": 80, "Y": 20}, "Position": {"X": 0, "Y": 0},
                      "LabelText": "Đập"}]}}}}
    j = tmp_path / "n.json"; j.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    txt = out.read_text(encoding="utf-8")
    assert 'text = "Đập"' in txt
    assert '\\u0110' not in txt and '\\u1ea' not in txt   # no unicode escapes


def test_build_reads_utf8_json(tmp_path):
    # CocosStudio JSON is UTF-8; reading with the platform default (cp1252) crashes
    # on non-cp1252 bytes. Build must decode as UTF-8.
    godot = tmp_path / "client"
    godot.mkdir()
    data = {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 100, "Y": 100},
        "Children": [{"Name": "lb", "ctype": "TextObjectData",
                      "Size": {"X": 80, "Y": 20}, "Position": {"X": 0, "Y": 0},
                      "LabelText": "Привет 名前"}]}}}}
    j = tmp_path / "n.json"
    j.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))   # must not raise
    assert out.exists()


def test_loadingbar_maps_to_textureprogressbar(tmp_path):
    import re as _re
    godot = tmp_path / "client"
    (godot / "assets" / "tex").mkdir(parents=True)
    (godot / "assets" / "tex" / "bar.png").write_bytes(b"\x89PNG\r\n")
    data = {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 400, "Y": 100},
        "Children": [{"Name": "pb", "ctype": "LoadingBarObjectData",
                      "Size": {"X": 312, "Y": 36}, "Position": {"X": 0, "Y": 0},
                      "ProgressInfo": 75,
                      "ImageFileData": {"Type": "Normal", "Path": "tex/bar.png"}}]}}}}
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    blk = _re.search(r'\[node name="pb"[^\[]*', text).group(0)
    assert 'type="TextureProgressBar"' in blk
    assert 'texture_progress = ExtResource(' in blk
    assert 'value = 75' in blk
    assert 'max_value = 100' in blk
    assert '# fill_texture' not in text   # no longer a dead comment


def test_bmfont_label_uses_native_size_not_default(tmp_path):
    import re as _re
    godot = tmp_path / "client"
    (godot / "assets" / "fonts").mkdir(parents=True)
    (godot / "assets" / "fonts" / "b.fnt").write_text(
        'info face="b" size=48 bold=0\ncommon lineHeight=120 base=90\n', encoding="utf-8")
    data = {"Type": "Scene", "Content": {"Content": {"ObjectData": {
        "Name": "root", "ctype": "SingleNodeObjectData", "Size": {"X": 200, "Y": 80},
        "Children": [{"Name": "lb", "ctype": "TextBMFontObjectData",
                      "Size": {"X": 100, "Y": 60}, "Position": {"X": 0, "Y": 0},
                      "LabelText": "x15",
                      "LabelBMFontFile_CNB": {"Path": "fonts/b.fnt"}}]}}}}
    j = tmp_path / "n.json"; j.write_text(json.dumps(data))
    out = tmp_path / "o.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    blk = _re.search(r'\[node name="lb"[^\[]*', out.read_text()).group(0)
    assert 'theme_override_font_sizes/font_size = 48' in blk   # info size (nominal), not 24 default


def test_rotation_sign_matches_cocos_clockwise():
    # cocos2d-x RotationSkewX positive = clockwise; Godot rotation positive = clockwise
    # (Y-down) → SAME sign, no negation.
    assert conv.CocosMath.rotation_deg({"RotationSkewX": 30, "RotationSkewY": 30}) == 30
    assert conv.CocosMath.rotation_deg({"RotationSkewX": -45, "RotationSkewY": -45}) == -45


def test_rotation_skew_average_keeps_sign():
    assert conv.CocosMath.rotation_deg({"RotationSkewX": 10, "RotationSkewY": 20}) == 15


def test_ext_fallback_with_dotted_directory(tmp_path):
    # directory name contains a dot, file ref has no usable extension swap target
    godot = tmp_path / "client"
    (godot / "assets" / "some.pack").mkdir(parents=True)
    (godot / "assets" / "some.pack" / "icon.png").write_bytes(b"\x89PNG\r\n")
    j = _make_node_json(tmp_path, "some.pack/icon.jpg")
    out = tmp_path / "out.tscn"
    conv.TscnBuilder(godot_root=godot).build(str(j), str(out))
    text = out.read_text()
    assert 'res://assets/some.pack/icon.png' in text
