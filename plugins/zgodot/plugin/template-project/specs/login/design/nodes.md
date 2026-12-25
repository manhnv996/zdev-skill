# Login — Nodes

## Scene tree

```
LoginPanel (Control) — anchor full rect, root panel
├── BgDim (ColorRect) — overlay tối toàn màn hình, color #000000 alpha 0.6
├── PanelBody (NinePatchRect) — khung panel chính, căn giữa màn hình
│   └── VBoxContainer — layout dọc toàn bộ nội dung panel
│       ├── Header (HBoxContainer) — dòng tiêu đề
│       │   ├── LblTitle (Label) — text "Đăng nhập"
│       │   └── BtnClose (TextureButton) — nút X đóng panel
│       ├── Body (VBoxContainer) — vùng nhập liệu
│       │   ├── LblUsername (Label) — nhãn "Tên đăng nhập"
│       │   ├── InputUsername (LineEdit) — placeholder "Tên đăng nhập"
│       │   ├── LblPassword (Label) — nhãn "Mật khẩu"
│       │   ├── InputPassword (LineEdit) — placeholder "Mật khẩu", secret=true
│       │   ├── BtnLogin (Button) — text "Đăng nhập", disabled khi input rỗng
│       │   └── LblError (Label) — thông báo lỗi, ẩn mặc định
│       └── Spinner (AnimatedSprite2D) — hiện chỉ khi state=LOADING
└── SfxPlayer (AudioStreamPlayer) — phát âm thanh sự kiện
```

## Node roles

| Node | Type | Vai trò |
|------|------|---------|
| LoginPanel | Control | Root, quản lý lifecycle, state machine, phát signals |
| BgDim | ColorRect | Overlay tối nền để focus vào panel |
| PanelBody | NinePatchRect | Khung panel chính, stretch 9-patch |
| VBoxContainer | VBoxContainer | Layout dọc toàn bộ nội dung |
| Header | HBoxContainer | Dòng tiêu đề — title + nút đóng |
| LblTitle | Label | Hiển thị tiêu đề "Đăng nhập" |
| BtnClose | TextureButton | Đóng panel, emit `panel_closed` |
| Body | VBoxContainer | Vùng form nhập username/password |
| LblUsername | Label | Nhãn "Tên đăng nhập" |
| InputUsername | LineEdit | Nhập tên đăng nhập, max_length=32 |
| LblPassword | Label | Nhãn "Mật khẩu" |
| InputPassword | LineEdit | Nhập mật khẩu, secret=true, max_length=64 |
| BtnLogin | Button | Gửi yêu cầu đăng nhập, disabled khi input không hợp lệ |
| LblError | Label | Hiện thông báo lỗi từ server hoặc validation, ẩn mặc định |
| Spinner | AnimatedSprite2D | Animation loading, chỉ hiện khi state=LOADING |
| SfxPlayer | AudioStreamPlayer | Phát sfx: tap, success, failed, panel_open |

## Exported vars

```gdscript
## Thời gian animation mở/đóng panel (giây)
@export var anim_open_duration: float = 0.3
@export var anim_close_duration: float = 0.2

## Timeout chờ phản hồi server (giây), 0 = không timeout
@export var request_timeout: float = 10.0

## Cho phép đóng panel bằng cách click BgDim
@export var close_on_bg_click: bool = true
```
