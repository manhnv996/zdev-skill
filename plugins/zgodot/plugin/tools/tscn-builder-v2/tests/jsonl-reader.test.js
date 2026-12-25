const { parseJsonl } = require("../lib/jsonl-reader");

describe("parseJsonl", () => {
  test("parses document header from first line", () => {
    const input = '{"type":"document","name":"scene","width":1280,"height":720}\n';
    const result = parseJsonl(input);
    expect(result.document).toEqual({ type: "document", name: "scene", width: 1280, height: 720 });
    expect(result.nodes).toEqual([]);
  });

  test("parses nodes and builds children arrays", () => {
    const lines = [
      '{"type":"document","name":"s","width":100,"height":100}',
      '{"id":1,"name":"Root","nodeType":"Node2D","parentId":null,"bounds":{"x":0,"y":0,"w":100,"h":100}}',
      '{"id":2,"name":"Child","nodeType":"Sprite2D","parentId":1,"bounds":{"x":10,"y":10,"w":50,"h":50},"png":"sprites/Child.png"}',
    ].join("\n");
    const result = parseJsonl(lines);
    expect(result.roots).toHaveLength(1);
    expect(result.roots[0].id).toBe(1);
    expect(result.roots[0].children).toHaveLength(1);
    expect(result.roots[0].children[0].id).toBe(2);
  });

  test("handles multiple roots", () => {
    const lines = [
      '{"type":"document","name":"s","width":100,"height":100}',
      '{"id":1,"name":"A","nodeType":"Sprite2D","parentId":null,"bounds":{"x":0,"y":0,"w":50,"h":50},"png":"sprites/A.png"}',
      '{"id":2,"name":"B","nodeType":"Sprite2D","parentId":null,"bounds":{"x":50,"y":0,"w":50,"h":50},"png":"sprites/B.png"}',
    ].join("\n");
    const result = parseJsonl(lines);
    expect(result.roots).toHaveLength(2);
  });

  test("preserves text and effects on nodes", () => {
    const lines = [
      '{"type":"document","name":"s","width":100,"height":100}',
      '{"id":1,"name":"lbl","nodeType":"Label","parentId":null,"bounds":{"x":0,"y":0,"w":100,"h":20},"text":{"contents":"Hello","fontSize":16,"baseline":18},"effects":{"solidFill":{"color":[255,0,0],"opacity":1}}}',
    ].join("\n");
    const result = parseJsonl(lines);
    expect(result.roots[0].text).toEqual({ contents: "Hello", fontSize: 16, baseline: 18 });
    expect(result.roots[0].effects).toEqual({ solidFill: { color: [255, 0, 0], opacity: 1 } });
  });

  test("handles nested groups 3 levels deep", () => {
    const lines = [
      '{"type":"document","name":"s","width":100,"height":100}',
      '{"id":1,"name":"G1","nodeType":"Node2D","parentId":null,"bounds":{"x":0,"y":0,"w":100,"h":100}}',
      '{"id":2,"name":"G2","nodeType":"Node2D","parentId":1,"bounds":{"x":0,"y":0,"w":100,"h":100}}',
      '{"id":3,"name":"Leaf","nodeType":"Sprite2D","parentId":2,"bounds":{"x":10,"y":10,"w":20,"h":20},"png":"sprites/Leaf.png"}',
    ].join("\n");
    const result = parseJsonl(lines);
    expect(result.roots[0].children[0].children[0].name).toBe("Leaf");
  });

  test("ignores blank lines", () => {
    const lines = [
      '{"type":"document","name":"s","width":100,"height":100}',
      '',
      '{"id":1,"name":"A","nodeType":"Sprite2D","parentId":null,"bounds":{"x":0,"y":0,"w":50,"h":50},"png":"sprites/A.png"}',
      '',
    ].join("\n");
    const result = parseJsonl(lines);
    expect(result.roots).toHaveLength(1);
  });
});
