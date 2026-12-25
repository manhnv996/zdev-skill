# {Feature} — Nodes

> File này do `zgodot-design-gen` tạo ra tại `specs/{feature}/design/nodes.md`.
> Đọc bởi: `zgodot:art` — để biết cần tạo node nào, loại gì, z-order.

## Scene tree

{FeatureRoot} (Control)
├── MarginContainer
│   └── VBoxContainer
│       ├── Header (HBoxContainer)
│       │   ├── LblTitle (Label)
│       │   └── BtnClose (TextureButton)
│       └── Body (PanelContainer)
│           └── ...
└── SfxPlayer (AudioStreamPlayer)

## Node roles

| Node | Type | Vai trò |
|------|------|---------|
| {FeatureRoot} | Control | Root, quản lý lifecycle và state |
| LblTitle | Label | Hiển thị tiêu đề |
| BtnClose | TextureButton | Đóng panel, emit panel_closed |

## Exported vars

```gdscript
@export var title: String = ""
@export var max_items: int = 99
```
