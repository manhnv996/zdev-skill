# Game Design Document — Sample Match-3 Game

**Phiên bản:** 1.0
**Scope:** L1–L50 client build
**Mục đích:** Tài liệu tham chiếu để QC tạo test case

> Ghi chú: Một số hệ thống bị tắt bằng feature flag, đánh dấu `[CODE CŨ - HIDDEN]` — không cần test.

---

## Mục lục

1. Tổng quan game
2. Board & Grid
3. Power-Up
4. Piggy Bank
5. Audio

---

## 1. Tổng quan game

Game Match-3 puzzle. Người chơi hoán đổi gem để phá blocker.

| Thông số | Giá trị |
|---|---|
| Thể loại | Match-3 |
| Engine | Cocos2d-x |
| Platform | Android |

---

## 2. Board & Grid

Bảng 10×9 ô. Mỗi ô có giá trị `slotMap[r][c]` = `0` (vô hình), `1` (playable), `2` (spawn).

Mỗi slot xếp lớp: BACKGROUND (Grass) → CONTENT (Gem) → OVERLAY (Chain) → EXCLUSIVE (Box).

Cơ chế rơi: gem rơi thẳng theo cột. Nếu bị Box chặn, gem rơi chéo sang ô kề dưới-trái trước, rồi dưới-phải. Boss đa ô chỉ rơi thẳng.

[CODE CŨ - HIDDEN] `splitDropConfig` — không dùng L1-50.

---

## 3. Power-Up

### 3.1 Rainbow

Khi player swap 5 gem cùng màu, hệ thống spawn 1 Rainbow gem ở vị trí swap. Rainbow có icon cầu vồng `imgRainbow`. Khi player swap Rainbow với gem màu X, toàn bộ gem màu X trên board nổ, trigger cascade.

Trong cascade phụ, nếu Rainbow được kích hoạt thì hiệu ứng nổ defer đến khi cascade hiện tại kết thúc — để tránh stack frame deep.

Khi spawn từ cascade, Rainbow có invulnerable window 0.3s (không thể bị Box đẩy).

### 3.2 Bomb

Khi player match 4 gem hàng dọc, spawn Bomb. Bomb nổ 3×3 quanh vị trí kích hoạt.

### 3.3 L-shape

Khi player match L (5 gem hình L), spawn L-PowerUp. Phá toàn bộ row + column tại điểm L.

---

## 4. Piggy Bank

### 4.1 Locked state

Khi `level < 5`, icon PiggyBank trên lobby (`PiggyBankIcon`) hiển thị overlay khoá `imgLocked`. Tap không mở popup, chỉ hiện toast hint "Mở khoá ở level 5".

### 4.2 Unlock and first activation

Khi `level >= 5` và `piggy.unlocked == false`, lần đầu mở lobby trigger cutscene unlock. Sau cutscene, `piggy.unlocked = true`, `piggy.balance = 0`.

### 4.3 Accumulation

Khi `piggy.unlocked == true` và `piggy.balance < piggy.cap` và player thắng 1 match, server credit `piggy.balance += matchReward` (xem `pusoy-sub-th-server/PiggyBank/config.json` field `matchReward`). Server fire event `piggy.accumulated`.

### 4.4 Cap clamping and full state

Khi `piggy.balance >= piggy.cap`, `piggy.balance` clamp tại `piggy.cap`. `piggy.full = true`. Icon hiện hiệu ứng glow `imgFullGlow`.

### 4.5 Smash flow

Khi `piggy.full == true` và player tap PiggyBankIcon, mở `PiggyBankPopup` hiển thị balance + cap. Khi player tap `SmashButton`, mở `SmashConfirmDialog`. Confirm Yes → server trả mảng reward, fire `piggy.smashed`. Player nhận reward qua `RewardClaimDialog`. Confirm No → dialog đóng, không state thay đổi.

### 4.6 Cooldown after smash

Sau smash, `piggy.unlocked` giữ true nhưng `piggy.balance` reset về 0. Player có thể tiếp tục accumulate ngay.

[CODE CŨ - HIDDEN] `piggy.megaMode` — không dùng L1-50.

---

## 5. Audio

Mỗi event chính có 1 SFX:
- Match: `sfx_match.mp3`
- Smash: `sfx_smash.mp3`
- Cascade: `sfx_cascade.mp3`

(Out of test scope — chỉ verify event fire, không verify audio playback.)
