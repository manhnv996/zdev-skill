# Lượt `3-sua-luu-publish`

Thời điểm: 2026-11-20T01:30:29.612Z

## Đối chứng — HeistEvent (file nguồn do Cocos Studio lưu)

| File | Bản publish | File nguồn so với lúc prepare |
|---|---|---|
| HeistEventBuyShieldGui | giống từng byte | không đổi |
| HeistEventGuideGui | giống từng byte | không đổi |
| HeistEventLayerRoadmap | giống từng byte | không đổi |
| HeistEventLayerVaultDetail | giống từng byte | không đổi |
| HeistEventLobbyIcon | giống từng byte | không đổi |
| HeistEventMainGui | giống từng byte | không đổi |
| HeistEventNodeGuidePlay | giống từng byte | không đổi |
| HeistEventNodeRoadmapMascot | giống từng byte | không đổi |
| HeistEventNodeRoadmapMilestoneSlot | giống từng byte | không đổi |
| HeistEventNodeSelectChallengeSlot | giống từng byte | không đổi |
| HeistEventPopupGui | giống từng byte | không đổi |
| HeistEventResultGui | giống từng byte | không đổi |
| HeistEventSelectChallengeGui | giống từng byte | không đổi |

## Dựng lại từ bản publish — Quà Tích Lũy

| File | Bản publish | File nguồn so với lúc prepare |
|---|---|---|
| ATSEventLayerReward | giống từng byte | không đổi |
| ATSEventLobbyIcon | giống từng byte | không đổi |
| ATSEventMainGui | giống từng byte | không đổi |
| ATSEventNodeRewardSlot | giống từng byte | không đổi |

## Công cụ dựng từ đầu — DevUiLayoutDemo

| File | Bản publish | File nguồn so với lúc prepare |
|---|---|---|
| DevUiLayoutDemoGui | KHÁC — xem chi tiết | Cocos Studio đã ghi lại — xem chi tiết |
| DevUiLayoutDemoNodeSlot | giống từng byte | không đổi |

File project `UI.ccs`: không đổi so với lúc prepare.

Tổng: bản publish giống từng byte 18 · khác 1 · chưa có 0 · chưa được ghi lại 0

## Chi tiết

### Bản publish `DevUiLayoutDemoGui.json` khác file mong đợi `docs/dev-ui-layout-test/ui/DevUiLayoutDemoGui.json`

```text
Scene/image_Bg/panel_Box · Position: mong đợi { "X": 40.0, "Y": 40.0 } | Cocos Studio { "X": 50.0, "Y": 40.0 }
Scene/image_Bg/panel_Box · PrePosition: mong đợi { "X": 0.0667, "Y": 0.1 } | Cocos Studio { "X": 0.0833, "Y": 0.1 }
Scene/image_Bg/panel_Box · LeftMargin: mong đợi 40.0 | Cocos Studio 50.0
Scene/image_Bg/panel_Box · RightMargin: mong đợi 440.0 | Cocos Studio 430.0
```

### File nguồn `DevUiLayoutDemoGui.csd`: dòng `-` là bản lúc prepare, dòng `+` là bản Cocos Studio ghi

```diff
@@ -36 +36 @@
-              <AbstractNodeData Name="panel_Box" ActionTag="-973376579" Tag="726" IconVisible="False" LeftMargin="40.0000" RightMargin="440.0000" TopMargin="280.0000" BottomMargin="40.0000" TouchEnable="True" ClipAble="False" BackColorAlpha="102" ColorAngle=" …
+              <AbstractNodeData Name="panel_Box" ActionTag="-973376579" Tag="726" IconVisible="False" LeftMargin="50.0000" RightMargin="430.0000" TopMargin="280.0000" BottomMargin="40.0000" TouchEnable="True" ClipAble="False" BackColorAlpha="102" ColorAngle=" …
@@ -39 +39 @@
-                <Position X="40.0000" Y="40.0000" />
+                <Position X="50.0000" Y="40.0000" />
@@ -42 +42 @@
-                <PrePosition X="0.0667" Y="0.1000" />
+                <PrePosition X="0.0833" Y="0.1000" />
```

