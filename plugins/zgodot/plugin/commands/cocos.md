# /cocos

Điều hướng đến skill Cocos→Godot phù hợp dựa trên loại file/task.

## Project Root — Bước đầu tiên bắt buộc

Trước khi chạy bất kỳ subcommand nào, skill sẽ tự detect project root:

1. Glob `client-cocos/` trong CWD → nếu có, dùng luôn
2. Không có → hỏi user:
   > "Không tìm thấy `client-cocos/` trong project hiện tại.
   > - Path Cocos2d-JSB project (chứa `client-cocos/`)?"
   > - Path Godot project (chứa `client/`)?"

Sau khi xác định, dùng nhất quán trong suốt session.

## Cách dùng

```
/cocos port-res                          → port toàn bộ resources (image, audio, font, particle)
/cocos port-file {path/to/file.js}       → port 1 file JS sang GDScript (1:1 path mirror)
/cocos shader {file.fsh}                 → convert Cocos GLSL shader sang .gdshader
/cocos spine {key}                       → convert Spine animation assets
/cocos spritesheet {file.plist}          → convert spritesheet .plist + .png sang SpriteFrames
/cocos ui {file.json}                    → convert CocosStudio UI JSON sang .tscn
/cocos localize                          → convert tất cả lang_xx.txt sang Godot CSV i18n
/cocos bind {file.gd}                    → bind @export var → @onready $NodePath từ .tscn
```

## Điều hướng

| Subcommand | Skill được gọi | Khi nào dùng |
|-----------|---------------|--------------|
| `port-res` | `cocos-port-res` | Copy toàn bộ resources theo loại (image/audio/font/particle) |
| `port-file` | `cocos-port-1-file` | Port đúng 1 file .js → .gd, strict 1:1 path mirror, không split |
| `shader` | `cocos-shader-convert` | Convert .fsh + .vsh → .gdshader, gộp cặp thành 1 file |
| `spine` | `cocos-spine-converter` | Import Spine assets vào Godot spine plugin |
| `spritesheet` | `cocos-spritesheet-convert` | Convert .plist + .png → SpriteFrames .tres + PNGs |
| `ui` | `cocos-ui-convert` | Convert CocosStudio JSON → .tscn |
| `localize` | `cocos-localize-convert` | Convert lang_xx.txt → Godot CSV, chuẩn hoá %s/%d → {name} |
| `bind` | `cocos-bind-nodes` | Map @export var → @onready $NodePath sau khi port file xong |

## Thứ tự khuyên dùng khi port cả project

```
/cocos port-res          → copy resources trước
/cocos ui {files}        → convert scenes
/cocos port-file {files} → convert từng file code
/cocos bind {files}      → bind nodes sau khi convert xong
/cocos localize          → convert i18n cuối cùng
```

Nếu không rõ subcommand nào phù hợp, mô tả file/task và Claude sẽ chọn skill đúng.
