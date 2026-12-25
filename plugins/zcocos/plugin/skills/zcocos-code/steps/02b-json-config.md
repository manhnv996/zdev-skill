# Step 2b — JSON config → .tres (deterministic)

Mục tiêu: với mỗi entity có `source_file: *.json` trong `specs/{feature}/design/entities.yaml`, convert JSON sang Godot Resource (`.gd` skeleton + `.tres` pre-parsed). Chạy 1 lần per feature, trước khi viết test (Step 3+).

Không subagent — main agent loop + chạy script.

## Bước 1 — Load context

```
specs/{feature}/design/entities.yaml   → liệt kê entity (mỗi entity .json có source_file + path)
.zcocos.local.json                     → client_path, godot_path (gọi sai = abort, /zcocos:start)
```

Lấy paths:
- `client_path` — root của Cocos source (chứa `source_file` relative).
- `godot_path` — root của Godot project (đích của `.gd` + `.tres`).

## Bước 2 — Iterate entities có JSON source

Với mỗi `entity` trong `entities.yaml` thoả:
- `kind: resource`
- `source_file` set + đuôi `.json`

Derive:
- `class_name` — từ `id` (`ENT.XConfig` → `XConfig`).
- `gd_path` — từ `path` field (vd `modules/lobby/data/channel_config.gd`); nếu thiếu → `modules/{feature}/data/{snake(class_name)}.gd`.
- `tres_path` — `assets/config/{snake(class_name)}.tres`.
- `gd_res_path` — `res://{gd_path}` (forward slashes).

## Bước 3 — Chạy converter

```
python {plugin_dir}/skills/zcocos-code/scripts/json_to_tres.py \
  --source-json   <client_path>/<source_file> \
  --gd-out        <godot_path>/<gd_path> \
  --tres-out      <godot_path>/<tres_path> \
  --class-name    <ClassName> \
  --gd-res-path   <res://gd_path> \
  --source-rel    <source_file>
```

Script:
- Tạo `.gd` skeleton (`class_name X extends Resource; @export var data: Dictionary = {}`) **chỉ khi file chưa tồn tại** — không ghi đè accessor đã impl.
- Luôn ghi đè `.tres` (re-run pickup edits ở JSON source).

## Bước 4 — Mark checklist

```yaml
json_config: done
json_config_entities:
  - {{ENT.XConfig}}: { gd: <gd_path>, tres: <tres_path> }
```

Trong `specs/{feature}/checklist.yml`.

## Runtime contract (impl reference)

Step 5 (impl) khi viết accessor cho `ENT.XConfig`:
```gdscript
var cfg := load("res://assets/config/x_config.tres") as XConfig
var v = cfg.data.get("TopKey", {}).get(id, {}).get("field", default)
```

Cấu trúc JSON keys = chính file JSON (impl Read file để xem). Không có shape/consumed_paths gì hết — file là spec.

## Exit

`json_config: done` trong checklist → Step 3 (testcases) chạy được. Test fixture có thể load `.tres` thật.
