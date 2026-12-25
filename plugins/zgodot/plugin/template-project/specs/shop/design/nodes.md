# ShopPanel — Nodes

## Scene tree

```
ShopPanel (Control) — root, quản lý state machine
├── BgDim (ColorRect) — overlay dim toàn màn hình, color: #00000088
├── PanelBody (NinePatchRect) — khung panel chính, wooden frame texture
│   └── VBoxContainer
│       ├── Header (HBoxContainer)
│       │   ├── LblTitle (Label) — text "Cửa hàng"
│       │   └── HBoxContainer — spacer + right controls
│       │       ├── LblGold (Label) — hiển thị gold hiện tại "🪙 0"
│       │       └── BtnClose (TextureButton) — đóng panel
│       ├── TabBar (TabContainer)
│       │   ├── TabWeapons (VBoxContainer) — tab "Vũ khí"
│       │   ├── TabArmor (VBoxContainer) — tab "Giáp"
│       │   └── TabPotions (VBoxContainer) — tab "Thuốc"
│       ├── ScrollContainer — scroll area cho item grid
│       │   └── ItemGrid (GridContainer) — columns=3, chứa ShopItemCard
│       │       └── [ShopItemCard instances...]
│       └── Footer (HBoxContainer) — thanh thông tin item đã chọn
│           ├── LblSelectedName (Label) — tên item đã chọn
│           ├── LblSelectedPrice (Label) — giá item "🪙 X"
│           └── BtnBuy (Button) — text "Mua"
├── Spinner (AnimatedSprite2D) — hiển thị khi LOADING, z=20
├── EmptyState (VBoxContainer) — hiển thị khi EMPTY, z=5
│   ├── ImgEmpty (TextureRect) — minh họa trống
│   └── LblEmptyMsg (Label) — "Không có vật phẩm trong danh mục này"
├── ErrorPanel (PanelContainer) — hiển thị khi ERROR, z=20
│   ├── LblErrorMsg (Label) — thông báo lỗi
│   └── BtnRetry (Button) — text "Thử lại"
└── SfxPlayer (AudioStreamPlayer) — phát âm thanh hiệu ứng
```

## Node roles

| Node | Type | Vai trò |
|------|------|---------|
| ShopPanel | Control | Root, quản lý lifecycle, state machine, kết nối server |
| BgDim | ColorRect | Overlay tối nền, click outside để đóng panel |
| PanelBody | NinePatchRect | Khung panel chính, wooden merchant frame |
| LblTitle | Label | Hiển thị tiêu đề "Cửa hàng" |
| LblGold | Label | Hiển thị số vàng hiện tại của người chơi |
| BtnClose | TextureButton | Đóng panel, emit signal panel_closed |
| TabBar | TabContainer | Chuyển đổi giữa các category item |
| TabWeapons | VBoxContainer | Tab chứa vũ khí |
| TabArmor | VBoxContainer | Tab chứa giáp |
| TabPotions | VBoxContainer | Tab chứa thuốc |
| ScrollContainer | ScrollContainer | Vùng scroll cho danh sách item |
| ItemGrid | GridContainer | Grid 3 cột hiển thị ShopItemCard |
| LblSelectedName | Label | Tên item người dùng đang chọn |
| LblSelectedPrice | Label | Giá item người dùng đang chọn |
| BtnBuy | Button | Nút mua item, disabled nếu không đủ gold hoặc đã sở hữu |
| Spinner | AnimatedSprite2D | Loading spinner, chỉ visible khi LOADING |
| EmptyState | VBoxContainer | Empty state, chỉ visible khi EMPTY |
| ImgEmpty | TextureRect | Hình minh họa giỏ hàng trống |
| LblEmptyMsg | Label | Thông báo không có item |
| ErrorPanel | PanelContainer | Error panel, chỉ visible khi ERROR |
| LblErrorMsg | Label | Thông báo lỗi từ server |
| BtnRetry | Button | Tải lại danh sách item |
| SfxPlayer | AudioStreamPlayer | Phát sfx mua hàng, đóng/mở panel |

## Exported vars

```gdscript
@export var categories: Array[String] = ["weapons", "armor", "potions"]
@export var max_items_per_page: int = 12
```

## ShopItemCard — scene riêng

```
ShopItemCard (PanelContainer)
├── VBoxContainer
│   ├── ImgIcon (TextureRect) — icon vật phẩm
│   ├── LblName (Label) — tên vật phẩm (tối đa 2 dòng)
│   └── HBoxContainer
│       ├── LblPrice (Label) — "🪙 X"
│       └── ImgOwned (TextureRect) — icon check nếu đã sở hữu
```
