# design-gen — Ví dụ feature lớn: Shop (3 tabs, purchase flow, tutorial)

Feature "shop" có: tab vật phẩm / tab skin / tab bundle, flow mua hàng có confirm,
tutorial lần đầu mở, và protocol với server. Đây là case cần split.

---

## Bước 0 — Quyết định flat hay split

AI tự đánh giá trước khi gen:

```
Scenes: ShopPanel (main) + ConfirmDialog + TutorialOverlay = 3 scenes  → split nodes
Flows:  browse tabs, purchase, tutorial                   = 3 subsystems → split flow
States: IDLE/LOADING/EMPTY/ERROR + SELECT/CONFIRM/PAYING/SUCCESS/FAIL
        + TUTORIAL_STEP_1..3                              = 12 states   → split flow
Commands/events server: 4                                               → flat ok
Classes: ShopItem, SkinItem, BundleItem, PurchaseResult   = 4           → flat ok
Scenarios dự kiến: ~25                                                  → split scenarios

→ Dùng split. Tạo index.md.
```

---

## Cấu trúc output

```
specs/shop/design/
├── index.md
├── nodes/
│   ├── nodes-main.md
│   ├── nodes-confirm.md
│   └── nodes-tutorial.md
├── flow/
│   ├── flow-browse.md
│   └── flow-purchase.md
├── data.yaml
├── protocol.yaml
├── scenarios/
│   ├── scenarios-happy.yaml
│   ├── scenarios-edge.yaml
│   └── scenarios-error.yaml
└── review.md
```

---

## index.md

```markdown
# Shop — Design Index

## Scope
Shop panel gồm 3 tabs (items/skins/bundles), flow mua hàng có confirm dialog,
và tutorial overlay lần đầu mở. Có network call lấy danh sách và thực hiện mua.

## Files cho Art agent (zgodot:art)
| File | Scope | Đọc khi |
|------|-------|---------|
| nodes/nodes-main.md | ShopPanel + 3 tabs | Luôn đọc |
| nodes/nodes-confirm.md | ConfirmDialog | Impl purchase flow |
| nodes/nodes-tutorial.md | TutorialOverlay | Impl tutorial |

## Files cho Code agent (zgodot:code)
| File | Scope | Đọc khi |
|------|-------|---------|
| flow/flow-browse.md | State machine tab browsing | Luôn đọc |
| flow/flow-purchase.md | Purchase + confirm flow | Impl purchase |
| data.yaml | Classes & API signatures | Luôn đọc |
| protocol.yaml | Server protocol | Impl network layer |
| scenarios/scenarios-happy.yaml | S-01..S-09 | Test phase |
| scenarios/scenarios-edge.yaml | S-10..S-19 | Test phase |
| scenarios/scenarios-error.yaml | S-20..S-29 | Test phase |

## Dependencies giữa files
- `flow-purchase.md` entry: state IDLE trong `flow-browse.md` (user nhấn BtnBuy)
- `nodes-confirm.md` được show/hide bởi logic trong `flow-purchase.md`
- `nodes-tutorial.md` check flag từ `ShopService.is_first_open()` khi vào state IDLE

## TBD còn lại
- Bundle discount logic: server tính hay client tính? → chặn `flow-purchase.md` phần pricing
- Tutorial step 3 content: chờ copy từ designer
```

---

## nodes/nodes-main.md

```markdown
# Shop — Nodes: ShopPanel (main)

## Scene tree
ShopPanel (Control, anchor FULL_RECT, CanvasLayer layer=10)
├── BgDim (ColorRect)
├── PanelContainer
│   ├── VBoxContainer
│   │   ├── Header (HBoxContainer)
│   │   │   ├── LblTitle (Label)              "Shop"
│   │   │   └── BtnClose (TextureButton)
│   │   ├── TabBar (HBoxContainer)
│   │   │   ├── BtnTabItems (Button)
│   │   │   ├── BtnTabSkins (Button)
│   │   │   └── BtnTabBundles (Button)
│   │   └── TabContent (Control)
│   │       ├── ItemsTab (ScrollContainer)    visible theo tab active
│   │       │   └── ItemsGrid (GridContainer)
│   │       ├── SkinsTab (ScrollContainer)
│   │       │   └── SkinsGrid (GridContainer)
│   │       └── BundlesTab (VBoxContainer)
│   │           └── BundlesList (VBoxContainer)
│   └── Footer (HBoxContainer)
│       ├── LblBalance (Label)
│       └── BtnTopUp (TextureButton)
├── LoadingOverlay (Control)                  visible khi LOADING
│   └── Spinner (AnimatedSprite2D)
└── EmptyState (Control)                      visible khi EMPTY
    ├── LblEmpty (Label)
    └── BtnRetry (Button)

## Node roles
| Node | Type | Vai trò |
|------|------|---------|
| ShopPanel | Control | Root, quản lý state machine chính |
| TabBar | HBoxContainer | Switch tab, emit tab_changed |
| ItemsGrid | GridContainer | Render ShopItemCard instances |
| LoadingOverlay | Control | Block input khi đang load |
| LblBalance | Label | Hiện balance từ WalletService |

## Exported vars
@export var default_tab: int = 0   # 0=items, 1=skins, 2=bundles
@export var items_per_row: int = 3
```

---

## nodes/nodes-confirm.md

```markdown
# Shop — Nodes: ConfirmDialog

## Scene tree
ConfirmDialog (Control, anchor CENTER, z_index=20)
├── BgDim (ColorRect)
└── PanelContainer
    └── VBoxContainer
        ├── LblItemName (Label)
        ├── LblPrice (Label)
        ├── LblBalanceAfter (Label)     "Số dư sau mua: X xu"
        └── HBoxContainer
            ├── BtnCancel (Button)
            └── BtnConfirm (TextureButton)

## Node roles
| Node | Vai trò |
|------|---------|
| ConfirmDialog | Hiện/ẩn bởi ShopPanel khi user nhấn mua |
| LblBalanceAfter | Tính realtime: balance - price |
| BtnConfirm | Emit confirmed(item_id), disable sau khi nhấn |

## Notes
- ConfirmDialog là child của ShopPanel, không phải scene riêng
- Không queue_free sau dùng — ẩn đi, reuse cho lần mua tiếp theo
```

---

## flow/flow-browse.md

```markdown
# Shop — Flow: Browse (state machine chính)

## States
| State | Mô tả | Nodes hiển thị |
|-------|-------|----------------|
| LOADING | Đang tải danh sách tab active | LoadingOverlay |
| IDLE | Hiện danh sách, chờ user | TabContent, Footer |
| EMPTY | Tab không có item | EmptyState |
| ERROR | Load thất bại | EmptyState (+ retry button) |

## Entry / Exit
- **Entry**: LOADING (khi ShopPanel._ready hoặc tab switch)
- **Exit**: user nhấn BtnClose → emit panel_closed → queue_free ShopPanel

## Transitions
| Từ | Trigger | Sang | Side effect |
|----|---------|------|-------------|
| — | panel open | LOADING | gọi ShopService.load_tab(tab) |
| LOADING | data về | IDLE | render items vào grid |
| LOADING | data rỗng | EMPTY | hiện EmptyState |
| LOADING | timeout/error | ERROR | hiện EmptyState + retry |
| IDLE | tab switch | LOADING | clear grid, gọi load_tab mới |
| IDLE | BtnBuy pressed | — | → hand off sang flow-purchase |
| ERROR | BtnRetry pressed | LOADING | gọi lại load_tab |
| * | BtnClose pressed | — | emit panel_closed, queue_free |

## Signals (emit ra ngoài)
| Signal | Payload | Khi |
|--------|---------|-----|
| panel_closed | — | user đóng |
| item_purchased | item_id: String | purchase thành công |
```

---

## flow/flow-purchase.md

```markdown
# Shop — Flow: Purchase

## Entry
Trigger từ `flow-browse` khi user nhấn BtnBuy trên 1 item (state IDLE).
Input: `item_id: String`, `price: int`.

## States
| State | Mô tả | UI |
|-------|-------|-----|
| CONFIRM | Chờ user xác nhận | ConfirmDialog hiện |
| PAYING | Đang gửi request mua | ConfirmDialog + spinner, BtnConfirm disabled |
| SUCCESS | Mua thành công | ConfirmDialog ẩn, toast "Mua thành công" |
| FAIL | Mua thất bại | ConfirmDialog hiện error label |

## Transitions
| Từ | Trigger | Sang | Side effect |
|----|---------|------|-------------|
| — | BtnBuy pressed | CONFIRM | show ConfirmDialog với item info |
| CONFIRM | BtnCancel pressed | — | hide ConfirmDialog, về IDLE browse |
| CONFIRM | BtnConfirm pressed | PAYING | gửi shop_purchase_req |
| PAYING | purchase_success_res | SUCCESS | update balance, emit item_purchased |
| PAYING | purchase_failed_res | FAIL | hiện error_code message |
| SUCCESS | — (auto 1.5s) | — | hide ConfirmDialog, về IDLE browse |
| FAIL | BtnRetry pressed | PAYING | gửi lại shop_purchase_req |
| FAIL | BtnCancel pressed | — | hide ConfirmDialog, về IDLE browse |

## Exit
Về lại `flow-browse` state IDLE sau SUCCESS hoặc cancel.

## TBD
- Bundle discount: server trả về final_price hay client tính? → chờ confirm backend
```

---

## data.yaml (flat — không cần split)

```yaml
feature: shop

classes:
  - name: ShopItem
    extends: Resource
    fields:
      - { name: id, type: String }
      - { name: name, type: String }
      - { name: price, type: int }
      - { name: icon_path, type: String }
      - { name: tab, type: String }   # "items" | "skins" | "bundles"

  - name: PurchaseResult
    extends: Resource
    fields:
      - { name: success, type: bool }
      - { name: new_balance, type: int }
      - { name: error_code, type: String, default: "" }

api:
  - func: load_tab
    params: [{ name: tab, type: String }]
    return: Array[ShopItem]
    description: Load items cho tab, cache 60s

  - func: purchase
    params: [{ name: item_id, type: String }]
    return: PurchaseResult
    description: Gửi request mua, trả kết quả

dependencies:
  - path: res://modules/shop/shop_service.gd
    reason: load_tab, purchase
  - path: res://modules/wallet/wallet_service.gd
    reason: đọc balance hiện tại
  - path: res://ui/components/toast/toast.gd
    reason: hiện thông báo mua thành công

constraints:
  - items_per_page: 20
  - purchase_timeout_sec: 10
  - cache_ttl_sec: 60
```

---

## scenarios/scenarios-happy.yaml

```yaml
feature: shop

happy_path:
  - id: S-01
    scenario: Mở shop lần đầu (tab items mặc định)
    expected: LOADING → items render đủ, balance hiện đúng

  - id: S-02
    scenario: Switch sang tab skins
    expected: LOADING → skins render, tab items bị clear

  - id: S-03
    scenario: Mua item thành công
    expected: ConfirmDialog hiện → confirm → PAYING → SUCCESS → balance trừ → toast

  - id: S-04
    scenario: Cancel mua ở ConfirmDialog
    expected: Dialog đóng, trở về danh sách, balance không đổi

  - id: S-05
    scenario: Đóng shop
    expected: Panel đóng, signal panel_closed emit, không crash
```

---

## scenarios/scenarios-edge.yaml

```yaml
feature: shop

edge_cases:
  - id: S-10
    scenario: Tab không có item nào
    expected: EMPTY state, hiện "Không có sản phẩm", không blank

  - id: S-11
    scenario: Switch tab nhanh liên tục
    expected: Chỉ load tab cuối cùng, không race condition

  - id: S-12
    scenario: Mở shop khi balance = 0
    expected: Items vẫn hiện, nút Buy vẫn bấm được, lỗi khi confirm

  - id: S-13
    scenario: Mở → đóng ngay khi đang LOADING
    expected: Cancel request, queue_free sạch, không memory leak

  - id: S-14
    scenario: Tutorial overlay: lần đầu mở
    expected: Tutorial hiện trước khi tab content tương tác được
```

---

## scenarios/scenarios-error.yaml

```yaml
feature: shop

error_cases:
  - id: S-20
    scenario: Load tab thất bại (timeout)
    expected: ERROR state sau 10s, nút Retry hiện

  - id: S-21
    scenario: Mua thất bại — ERR_INSUFFICIENT_BALANCE
    expected: Dialog hiện "Không đủ xu", nút TopUp, nút Cancel

  - id: S-22
    scenario: Mua thất bại — ERR_ITEM_SOLD_OUT
    expected: Dialog hiện "Hết hàng", BtnConfirm ẩn, item đánh dấu sold out

  - id: S-23
    scenario: Mua timeout (server không respond sau 10s)
    expected: FAIL state, nút Retry + Cancel
```

---

## Lưu ý khi self-review file split

Ngoài checklist thông thường, kiểm tra thêm:

- `index.md` có list đúng tất cả file đã gen không?
- `flow-purchase.md` có ghi rõ entry từ `flow-browse.md` không?
- `nodes-confirm.md` có note rõ là child của ShopPanel, không tạo scene riêng không?
- Scenarios range ID không chồng nhau giữa 3 file không? (happy S-01..09, edge S-10..19, error S-20..29)
- TBD trong `flow-purchase.md` (bundle discount) có được liệt kê trong `index.md` section TBD không?
