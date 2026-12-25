const { generateTscn } = require("../lib/tscn-emitter");

function makeNode(id, name, nodeType, opts = {}) {
  return {
    id,
    name,
    nodeType,
    parentId: opts.parentId ?? null,
    bounds: opts.bounds || { x: 0, y: 0, w: 100, h: 50 },
    png: opts.png || undefined,
    text: opts.text || undefined,
    effects: opts.effects || undefined,
    anchor: opts.anchor || undefined,
    children: opts.children || [],
  };
}

describe("generateTscn", () => {
  test("emits gd_scene header with correct load_steps", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const roots = [makeNode(1, "Root", "Node2D")];
    const tscn = generateTscn(doc, roots);
    expect(tscn).toMatch(/^\[gd_scene load_steps=1 format=3 uid="uid:\/\/[a-z0-9]+"\]/);
  });

  test("emits ext_resource for Sprite2D with png", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const roots = [makeNode(1, "img", "Sprite2D", { png: "sprites/img.png" })];
    const tscn = generateTscn(doc, roots);
    expect(tscn).toContain('[ext_resource type="Texture2D"');
    expect(tscn).toContain('path="res://sprites/img.png"');
  });

  test("emits Sprite2D node with center position and texture", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const sprite = makeNode(1, "img", "Sprite2D", {
      bounds: { x: 100, y: 200, w: 50, h: 30 },
      png: "sprites/img.png",
    });
    const roots = [sprite];
    const tscn = generateTscn(doc, roots);
    expect(tscn).toContain('position = Vector2(125, 215)'); // x + w/2, y + h/2
    expect(tscn).toContain('texture = ExtResource(');
  });

  test("emits Label with text, fontSize, and baseline positioning", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const label = makeNode(1, "lbl", "Label", {
      bounds: { x: 10, y: 20, w: 80, h: 16 },
      text: { contents: "Hello World", fontSize: 16, baseline: 36 },
    });
    const roots = [label];
    const tscn = generateTscn(doc, roots);
    expect(tscn).toContain('[node name="lbl" type="Label"]');
    expect(tscn).toContain('text = "Hello World"');
    expect(tscn).toContain('theme_override_font_sizes/font_size = 16');
  });

  test("emits Button as TextureButton with texture_normal", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const btn = makeNode(1, "btn", "Button", {
      bounds: { x: 50, y: 60, w: 200, h: 80 },
      png: "sprites/btn.png",
    });
    const roots = [btn];
    const tscn = generateTscn(doc, roots);
    expect(tscn).toContain('type="TextureButton"');
    expect(tscn).toContain('texture_normal = ExtResource(');
    expect(tscn).toContain('size = Vector2(200, 80)');
  });

  test("emits relative position for children", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const child = makeNode(2, "child", "Sprite2D", {
      parentId: 1,
      bounds: { x: 110, y: 220, w: 30, h: 20 },
      png: "sprites/child.png",
    });
    const root = makeNode(1, "group", "Node2D", {
      bounds: { x: 100, y: 200, w: 200, h: 200 },
      children: [child],
    });
    const roots = [root];
    const tscn = generateTscn(doc, roots);
    // child center relative to parent: (110-100 + 30/2, 220-200 + 20/2) = (25, 30)
    expect(tscn).toContain('position = Vector2(25, 30)');
  });

  test("emits parent path for nested nodes", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const leaf = makeNode(3, "leaf", "Sprite2D", {
      parentId: 2,
      bounds: { x: 0, y: 0, w: 10, h: 10 },
      png: "sprites/leaf.png",
    });
    const mid = makeNode(2, "mid", "Node2D", {
      parentId: 1,
      bounds: { x: 0, y: 0, w: 100, h: 100 },
      children: [leaf],
    });
    const root = makeNode(1, "root", "Node2D", {
      bounds: { x: 0, y: 0, w: 100, h: 100 },
      children: [mid],
    });
    const tscn = generateTscn(doc, [root]);
    expect(tscn).toContain('parent="."');       // mid's parent
    expect(tscn).toContain('parent="./mid"');    // leaf's parent
  });

  test("emits dropShadow effect as theme overrides on Label", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const label = makeNode(1, "lbl", "Label", {
      bounds: { x: 0, y: 0, w: 100, h: 20 },
      text: { contents: "X", fontSize: 16, baseline: null },
      effects: { dropShadow: { color: [0, 0, 0], opacity: 0.75, angle: 120, distance: 5 } },
    });
    const tscn = generateTscn(doc, [label]);
    expect(tscn).toContain("theme_override_colors/font_shadow_color = Color(0.0000, 0.0000, 0.0000, 0.7500)");
    expect(tscn).toContain("theme_override_constants/shadow_offset_x =");
    expect(tscn).toContain("theme_override_constants/shadow_offset_y =");
  });

  test("emits stroke effect as outline on Label", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const label = makeNode(1, "lbl", "Label", {
      bounds: { x: 0, y: 0, w: 100, h: 20 },
      text: { contents: "X", fontSize: 16, baseline: null },
      effects: { stroke: { color: [255, 0, 0], opacity: 1, size: 3 } },
    });
    const tscn = generateTscn(doc, [label]);
    expect(tscn).toContain("theme_override_colors/font_outline_color = Color(1.0000, 0.0000, 0.0000, 1.0000)");
    expect(tscn).toContain("theme_override_constants/outline_size = 3");
  });

  test("emits solidFill as font_color on Label", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const label = makeNode(1, "lbl", "Label", {
      bounds: { x: 0, y: 0, w: 100, h: 20 },
      text: { contents: "X", fontSize: 16, baseline: null },
      effects: { solidFill: { color: [249, 77, 24], opacity: 1 } },
    });
    const tscn = generateTscn(doc, [label]);
    expect(tscn).toContain("theme_override_colors/font_color = Color(0.9765, 0.3020, 0.0941, 1.0000)");
  });

  test("emits solidFill as modulate on non-Label", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const sprite = makeNode(1, "sp", "Sprite2D", {
      bounds: { x: 0, y: 0, w: 50, h: 50 },
      png: "sprites/sp.png",
      effects: { solidFill: { color: [100, 200, 50], opacity: 0.8 } },
    });
    const tscn = generateTscn(doc, [sprite]);
    expect(tscn).toContain("modulate = Color(0.3922, 0.7843, 0.1961, 0.8000)");
  });

  test("emits ColorRect node with position and size", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const rect = makeNode(1, "bg", "ColorRect", {
      bounds: { x: 10, y: 20, w: 300, h: 200 },
    });
    const tscn = generateTscn(doc, [rect]);
    expect(tscn).toContain('[node name="bg" type="ColorRect"]');
    expect(tscn).toContain("position = Vector2(10, 20)");
    expect(tscn).toContain("size = Vector2(300, 200)");
  });

  test("emits Node2D with anchor as Control with anchor_* and offset_* lines", () => {
    const doc = { name: "test", width: 1000, height: 500 };
    const root = makeNode(1, "Panel", "Node2D", {
      bounds: { x: 100, y: 50, w: 800, h: 400 },
      anchor: {
        left: 0, right: 1, top: 0, bottom: 1,
        offsetLeft: 100, offsetRight: -100, offsetTop: 50, offsetBottom: -50,
      },
    });
    const tscn = generateTscn(doc, [root]);
    expect(tscn).toContain('[node name="Panel" type="Control"]');
    expect(tscn).toContain("anchor_left = 0");
    expect(tscn).toContain("anchor_right = 1");
    expect(tscn).toContain("anchor_top = 0");
    expect(tscn).toContain("anchor_bottom = 1");
    expect(tscn).toContain("offset_left = 100");
    expect(tscn).toContain("offset_right = -100");
    expect(tscn).toContain("offset_top = 50");
    expect(tscn).toContain("offset_bottom = -50");
    expect(tscn).not.toContain('type="Node2D"');
  });

  test("Node2D without anchor emits as plain Node2D (regression)", () => {
    const doc = { name: "test", width: 100, height: 100 };
    const root = makeNode(1, "Plain", "Node2D", {
      bounds: { x: 0, y: 0, w: 100, h: 100 },
    });
    const tscn = generateTscn(doc, [root]);
    expect(tscn).toContain('[node name="Plain" type="Node2D"]');
  });

  test("emits pinned sprite as TextureRect with anchors and texture", () => {
    const doc = { name: "test", width: 1000, height: 500 };
    const node = makeNode(1, "bg", "TextureRect", {
      bounds: { x: 0, y: 0, w: 1000, h: 500 },
      png: "sprites/bg.png",
      anchor: {
        left: 0, right: 1, top: 0, bottom: 1,
        offsetLeft: 0, offsetRight: 0, offsetTop: 0, offsetBottom: 0,
      },
    });
    const tscn = generateTscn(doc, [node]);
    expect(tscn).toContain('[node name="bg" type="TextureRect"]');
    expect(tscn).toContain("anchor_right = 1");
    expect(tscn).toContain("anchor_bottom = 1");
    expect(tscn).toContain("texture = ExtResource(");
    expect(tscn).not.toContain("position = Vector2");
  });

  test("pinned Label emits anchors instead of position/size", () => {
    const doc = { name: "test", width: 1000, height: 500 };
    const lbl = makeNode(1, "lbl", "Label", {
      bounds: { x: 100, y: 50, w: 200, h: 32 },
      text: { contents: "Hi", fontSize: 24, baseline: null },
      anchor: {
        left: 0, right: 0, top: 0, bottom: 0,
        offsetLeft: 100, offsetRight: 300, offsetTop: 50, offsetBottom: 82,
      },
    });
    const tscn = generateTscn(doc, [lbl]);
    expect(tscn).toContain('[node name="lbl" type="Label"]');
    expect(tscn).toContain("anchor_left = 0");
    expect(tscn).toContain("offset_left = 100");
    expect(tscn).toContain('text = "Hi"');
    expect(tscn).not.toContain("position = Vector2");
    expect(tscn).not.toContain("size = Vector2");
  });

  test("pinned Button emits anchors on TextureButton", () => {
    const doc = { name: "test", width: 1000, height: 500 };
    const btn = makeNode(1, "btn", "Button", {
      bounds: { x: 800, y: 0, w: 100, h: 80 },
      png: "sprites/btn.png",
      anchor: {
        left: 1, right: 1, top: 0, bottom: 0,
        offsetLeft: -200, offsetRight: -100, offsetTop: 0, offsetBottom: 80,
      },
    });
    const tscn = generateTscn(doc, [btn]);
    expect(tscn).toContain('type="TextureButton"');
    expect(tscn).toContain("anchor_left = 1");
    expect(tscn).toContain("offset_left = -200");
    expect(tscn).toContain("texture_normal = ExtResource(");
    expect(tscn).not.toContain("position = Vector2");
    expect(tscn).not.toContain("size = Vector2");
  });

  test("pinned ColorRect emits anchors", () => {
    const doc = { name: "test", width: 1000, height: 500 };
    const rect = makeNode(1, "bg", "ColorRect", {
      bounds: { x: 0, y: 0, w: 1000, h: 500 },
      anchor: {
        left: 0, right: 1, top: 0, bottom: 1,
        offsetLeft: 0, offsetRight: 0, offsetTop: 0, offsetBottom: 0,
      },
    });
    const tscn = generateTscn(doc, [rect]);
    expect(tscn).toContain('[node name="bg" type="ColorRect"]');
    expect(tscn).toContain("anchor_right = 1");
    expect(tscn).toContain("anchor_bottom = 1");
    expect(tscn).not.toContain("position = Vector2");
    expect(tscn).not.toContain("size = Vector2");
  });
});
