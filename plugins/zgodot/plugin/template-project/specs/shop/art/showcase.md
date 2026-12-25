# ShopPanel — Showcase

## Scene

`client/preview/shop/ShowcaseShop.tscn`

## Mô tả

Showcase scene có toolbar bên trái với các button để trigger từng state của ShopPanel. Dùng để review visual và animation mà không cần kết nối server thật.

## States covered

| State | Toolbar button | Visual check |
|-------|---------------|-------------|
| IDLE | BtnIdle | ItemGrid 6 items visible, Footer hiển thị, không có Spinner |
| LOADING | BtnLoading | Spinner quay, ItemGrid ẩn |
| CONFIRMING | BtnConfirming | Dialog confirm "Mua Kiếm Sắt với giá 🪙 80?" overlay |
| PURCHASING | BtnPurchasing | Spinner over BtnBuy, BtnBuy disabled |
| SUCCESS | BtnSuccess | Gold flash animation, owned badge trên Kiếm Sắt |
| EMPTY | BtnEmpty | EmptyState visible với illustration và text |
| ERROR | BtnError | ErrorPanel visible với lỗi mẫu và BtnRetry |

## Node states covered

| Node | States testable | How |
|------|----------------|-----|
| BtnClose | normal/hover/pressed | mouseover + click |
| BtnBuy | normal/disabled | BtnIdle (enabled) vs BtnIdle_NoGold (disabled) |
| ShopItemCard | normal/selected/owned | click card, BtnIdle pre-selects item có owned=true |
| TabBar | switch tab animation | click từng tab trong BtnIdle state |
| LblGold | flash animation | BtnSuccess trigger |
| Spinner | rotate animation | BtnLoading trigger |
| EmptyState | visible/hidden | BtnEmpty toggle |
| ErrorPanel | visible/hidden | BtnError toggle |
| BtnRetry | click → back to LOADING | click khi ErrorPanel visible |

## Extra toolbar buttons

| Button | Tác dụng |
|--------|---------|
| BtnIdle_NoGold | IDLE với gold=10, item giá 80 → BtnBuy disabled |
| BtnIdle_Owned | IDLE với item đã owned → BtnBuy text "Đã sở hữu" |
| BtnSelectItem | Chọn item đầu tiên trong grid để xem Footer |
| BtnResetAll | Reset về state ban đầu |
