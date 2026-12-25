const fs = require("fs");
const path = require("path");
const { parseJsonl } = require("../lib/jsonl-reader");
const { generateTscn } = require("../lib/tscn-emitter");

describe("tscn-builder-v2 integration", () => {
  // Construct a realistic JSONL scenario matching the demo project structure
  const jsonl = [
    '{"type":"document","name":"offer_refill","width":1280,"height":720}',
    '{"id":1541,"name":"Group 91 copy","nodeType":"Node2D","parentId":null,"bounds":{"x":0,"y":0,"w":1280,"h":720}}',
    '{"id":633,"name":"refill_btn_close","nodeType":"Button","parentId":1541,"bounds":{"x":1184,"y":116,"w":92,"h":63},"png":"sprites/refill_btn_close.png"}',
    '{"id":657,"name":"lb_time_remain","nodeType":"Label","parentId":1541,"bounds":{"x":449,"y":336,"w":90,"h":26},"text":{"contents":"2:00:00","fontSize":26,"baseline":362},"effects":{"solidFill":{"color":[249,77,24],"opacity":1}}}',
    '{"id":697,"name":"CoinFront","nodeType":"Sprite2D","parentId":1541,"bounds":{"x":763,"y":252,"w":49,"h":49},"png":"sprites/CoinFront.png"}',
  ].join("\n");

  let tscn;

  beforeAll(() => {
    const { document, roots } = parseJsonl(jsonl);
    tscn = generateTscn(document, roots);
  });

  test("contains gd_scene header", () => {
    expect(tscn).toMatch(/\[gd_scene load_steps=\d+ format=3/);
  });

  test("contains ext_resource for each sprite", () => {
    expect(tscn).toContain('path="res://sprites/refill_btn_close.png"');
    expect(tscn).toContain('path="res://sprites/CoinFront.png"');
  });

  test("does not create ext_resource for Label", () => {
    expect(tscn).not.toContain("lb_time_remain.png");
  });

  test("root node has no parent attribute", () => {
    expect(tscn).toContain('[node name="Group 91 copy" type="Node2D"]');
  });

  test("child nodes reference parent path", () => {
    expect(tscn).toContain('parent="."');
  });

  test("Button emits as TextureButton", () => {
    expect(tscn).toContain('type="TextureButton"');
    expect(tscn).toContain("texture_normal = ExtResource(");
  });

  test("Label has text and font_color from solidFill", () => {
    expect(tscn).toContain('text = "2:00:00"');
    expect(tscn).toContain("theme_override_font_sizes/font_size = 26");
    expect(tscn).toContain("theme_override_colors/font_color = Color(0.9765, 0.3020, 0.0941, 1.0000)");
  });

  test("Sprite2D uses center positioning", () => {
    // CoinFront: bounds (763,252,49,49) relative to parent (0,0) → center (787.5, 276.5)
    expect(tscn).toContain("position = Vector2(787.5, 276.5)");
  });
});
