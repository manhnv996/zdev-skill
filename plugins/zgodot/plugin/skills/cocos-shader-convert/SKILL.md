---
name: cocos-shader-convert
description: "Utility: Hướng dẫn convert Cocos GLSL shader (.fsh/.vsh/.frag/.vert) sang Godot .gdshader. Gộp cặp .fsh+.vsh thành 1 file. Test render để verify."
user-invocable: false
---

# cocos-shader-convert — Cocos GLSL → Godot .gdshader

## Project Root Discovery (PHẢI check trước)

```
1. Glob "client-cocos/res/shaders/**/*.fsh" trong CWD
   - Tìm thấy → COCOS_ROOT = CWD, GODOT_ROOT = CWD/client
   - Không thấy → Hỏi user:
     "Không tìm thấy client-cocos/res/shaders/ trong CWD.
      Path Cocos2d-JSB project (chứa client-cocos/)?
      Path Godot project (chứa client/)?"
```

Tất cả path source/target bên dưới đều relative từ COCOS_ROOT / GODOT_ROOT.

## Usage

```
/cocos-shader-convert <shader_name>
/cocos-shader-convert --all
/cocos-shader-convert --list        # list shaders cần convert (referenced + not done)
```

- `<shader_name>`: tên shader không có ext (e.g. `shaderGray`, `sliver`, `liquid`)
- Script tự tìm pair `.fsh`+`.vsh` hoặc `.frag`+`.vert` trong `client-cocos/res/shaders/`
- Output: `client/assets/shaders/<snake_name>.gdshader` (1 file gộp cả vertex + fragment)

## Source → Target

```
client-cocos/res/shaders/shaderGray.fsh  ┐
                         shaderGray.vsh  ┴──→  client/assets/shaders/shader_gray.gdshader
```

Nhiều cặp đi chung stem:
- `sliver.fsh` + `sliver.vsh` → `sliver.gdshader`
- `sliverSpine.fsh` + `sliverSpine.vsh` → `sliver_spine.gdshader`
- `liquid.frag` + `liquid.vert` → `liquid.gdshader`
- `shaderGray.fsh` + `shaderGray.vsh` → `shader_gray.gdshader`

Single-file shaders (chỉ fragment hoặc chỉ vertex):
- `custom_color.fsh` (only) → `custom_color.gdshader`
- `generic.vsh` (only) → `generic.gdshader` hoặc dùng làm pair cho nhiều `.fsh`
- `forceDepth.vert` (only) → `force_depth.gdshader`

## Shader Type Detection

Godot `shader_type` chọn theo context:

| Cocos usage | Godot `shader_type` | Lý do |
|-------------|---------------------|-------|
| Sprite 2D, Label | `canvas_item` | 2D rendering |
| Spine (`sliverSpine`) | `canvas_item` | Spine2D dùng canvas_item |
| `shader3d.vsh` | `spatial` | 3D rendering |
| Post-process effect | `canvas_item` (on ColorRect full-screen) | 2D overlay |

**Default:** `canvas_item` (game này là 2D card game).

## Syntax Mapping — Cocos GLSL ES 2.0 → Godot .gdshader

### Built-in uniforms

| Cocos | Godot (`canvas_item`) |
|-------|----------------------|
| `CC_Texture0` | `TEXTURE` |
| `CC_PMatrix` | (không cần — built-in transform) |
| `CC_MVMatrix` | (không cần) |
| `v_texCoord` (varying) | `UV` (built-in) |
| `v_fragmentColor` (varying) | `COLOR` (modulate vào trong `void fragment()`) |
| `gl_FragColor` | `COLOR` (output trong `fragment()`) |
| `gl_Position` | (không cần — built-in) |
| `a_position`, `a_texCoord`, `a_color` | (built-in, không khai báo) |
| `texture2D(tex, uv)` | `texture(tex, uv)` |

### User uniforms

| Cocos | Godot |
|-------|-------|
| `uniform float alpha;` | `uniform float alpha : hint_range(0.0, 1.0) = 1.0;` |
| `uniform vec4 color;` | `uniform vec4 color : source_color = vec4(1.0);` |
| `uniform sampler2D u_noise;` | `uniform sampler2D u_noise;` |
| `uniform vec2 resolution;` | `uniform vec2 resolution;` |

### Functions

| Cocos (GLSL ES 2.0) | Godot | Notes |
|---------------------|-------|-------|
| `void main()` in `.fsh` | `void fragment()` | |
| `void main()` in `.vsh` | `void vertex()` | Hiếm khi cần cho canvas_item |
| `precision lowp float;` | (xóa) | Godot không cần |
| `#ifdef GL_ES` block | (xóa) | |
| `mix(a, b, t)` | `mix(a, b, t)` | Giống |
| `clamp`, `smoothstep`, `step` | giống | |

### Varying → Built-in

Cocos truyền varying `v_texCoord`, `v_fragmentColor` từ vertex sang fragment. Godot tự làm — chỉ cần dùng `UV` và `COLOR` trong `fragment()`:

```glsl
// Cocos .fsh
varying vec2 v_texCoord;
varying vec4 v_fragmentColor;
void main() {
    vec4 c = texture2D(CC_Texture0, v_texCoord);
    gl_FragColor = c * v_fragmentColor;
}
```
```gdshader
// Godot (canvas_item)
shader_type canvas_item;
void fragment() {
    COLOR = texture(TEXTURE, UV) * COLOR;
}
```

## Special Cases

### 1. Vertex shader chỉ pass-through → bỏ luôn

Nếu `.vsh` chỉ làm `gl_Position = CC_PMatrix * a_position; v_texCoord = a_texCoord;` → **không cần port** (built-in Godot xử lý). Chỉ cần port `.fsh`.

### 2. Spine shader (`sliverSpine`)

Spine dùng `canvas_item` trong Godot. Apply material qua `SpineSprite.material` hoặc `SpineSlotNode.material`.

### 3. 3D shader (`shader3d.vsh`)

Dùng `shader_type spatial;`. Built-in mapping khác:
- `VERTEX`, `NORMAL`, `UV` trong `vertex()`
- `ALBEDO`, `METALLIC` trong `fragment()`

### 4. Post-process (disort, fakeLight, liquid)

Thường dùng `SCREEN_TEXTURE` trong Godot:
```gdshader
uniform sampler2D SCREEN_TEXTURE : hint_screen_texture, filter_linear_mipmap;
```

## Example: shaderGray Conversion

**Source `shaderGray.fsh`:**
```glsl
#ifdef GL_ES
precision lowp float;
#endif

varying vec2 v_texCoord;
uniform sampler2D u_texture;
varying vec4 v_fragmentColor;
uniform float alpha;
void main() {
    vec4 texColor = texture2D(CC_Texture0, v_texCoord);
    float gray = 0.299*texColor.r + 0.587*texColor.g + 0.114*texColor.b;
    gl_FragColor = vec4(gray, gray, gray, texColor.a * alpha) * v_fragmentColor;
}
```

**Source `shaderGray.vsh`:** (pass-through, bỏ)

**Target `shader_gray.gdshader`:**
```gdshader
shader_type canvas_item;

uniform float alpha : hint_range(0.0, 1.0) = 1.0;

void fragment() {
    vec4 tex_color = texture(TEXTURE, UV);
    float gray = dot(tex_color.rgb, vec3(0.299, 0.587, 0.114));
    COLOR = vec4(vec3(gray), tex_color.a * alpha) * COLOR;
}
```

**Usage in Godot:**
```gdscript
var mat := ShaderMaterial.new()
mat.shader = preload("res://assets/shaders/shader_gray.gdshader")
mat.set_shader_parameter("alpha", 0.8)
$Sprite2D.material = mat
```

## Conversion Steps (AI Manual)

Khi user gọi `/cocos-shader-convert <name>`:

1. **Find source** — `client-cocos/res/shaders/{name}.fsh` + `{name}.vsh`
2. **Read both files**
3. **Analyze**:
   - Vertex shader có custom logic (không chỉ pass-through)? → cần port `vertex()`
   - Fragment dùng uniforms nào? → map sang Godot uniforms
   - Có dùng `CC_*` builtins nào? → map sang Godot builtins
4. **Detect shader_type**:
   - Filename chứa `spine` → `canvas_item`
   - `shader3d*` → `spatial`
   - Còn lại → `canvas_item`
5. **Write** `client/assets/shaders/{snake_name}.gdshader`
6. **Validate** bằng `mcp__godot-editor__shader_read` hoặc tạo material test
7. **Test** bằng `mcp__godot-editor__script_validate` trên 1 scene test

## MCP Test Workflow

Sau khi convert xong 1 shader, dùng MCP để verify:

```
1. mcp__godot-editor__shader_create(path="res://assets/shaders/shader_gray.gdshader", ...)
   HOẶC viết file trực tiếp bằng Write tool

2. mcp__godot-editor__shader_read(path=...) → verify syntax

3. Tạo test scene:
   mcp__godot-editor__scene_create(name="test_shader_gray")
   mcp__godot-editor__node_add(type="Sprite2D", name="TestSprite")
   mcp__godot-editor__node_set_property(node="TestSprite", prop="texture", value=<any texture>)

4. Apply material:
   mcp__godot-editor__node_set_subresource(
       node="TestSprite",
       prop="material",
       type="ShaderMaterial",
       shader="res://assets/shaders/shader_gray.gdshader"
   )

5. mcp__godot-editor__scene_play()
6. mcp__godot-editor__game_get_screenshot() → visual verify grayscale
7. mcp__godot-editor__editor_get_errors() → check compile errors
```

## Bulk Script (Referenced Only)

Script chạy bulk chỉ convert 21 shaders được reference:

```bash
# List referenced shaders (same detection as gen_checklist_res.py)
python3 tools/list_referenced_shaders.py

# Output:
#   custom_color.fsh
#   sliver.fsh + sliver.vsh
#   shaderGray.fsh + shaderGray.vsh
#   ...
```

**LƯU Ý:** Không có auto-converter hoàn chỉnh — syntax mapping đơn giản nhưng logic shader cần human review. AI phải đọc từng shader, hiểu intent, rồi viết lại bằng Godot DSL.

## Conversion Priority (21 files)

**Batch 1 — Simple (5 files):** dịch thẳng, ~10 phút/shader
- `shaderGray.fsh` + `shaderGray.vsh` → `shader_gray.gdshader` ✅ (đã test)
- `gray.vsh` → (chỉ dùng làm pair? check caller)
- `custom_color.fsh`
- `generic.vsh`
- `label.vsh`

**Batch 2 — Medium (10 files):** cần hiểu effect trước khi port
- `sliver.fsh` + `sliver.vsh`
- `sliverSpine.fsh` + `sliverSpine.vsh`
- `fakeLight.frag`
- `disort.fsh`
- `disortLight.fsh`
- `water.fsh`
- `water2.fsh`
- `forceDepth.vert`
- `shader.vsh`

**Batch 3 — Complex (6 files):** cần test visual kỹ
- `liquid.frag` + `liquid.vert`
- `normalTexture.frag`
- `shader3d.vsh` (3D spatial — khác flow)

## Status Tracking

Update checklist sau khi convert xong 1 shader:
```bash
python3 .claude/skills/porting-checklist-res/gen_checklist_res.py --type shader --update
```

Script auto-detect `.gdshader` tồn tại trong `client/assets/shaders/` và đánh ✅.
