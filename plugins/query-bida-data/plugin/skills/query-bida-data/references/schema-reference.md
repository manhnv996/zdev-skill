# Schema Reference

Complete field details for all 15 log folders, segment codes, game constants, and payment types.

## Table of Contents
1. [UID Column Positions](#uid-column-positions)
2. [Login Fields (bida_metric_g6_login)](#login-fields)
3. [Register Fields (bida_metric_g6_register)](#register-fields)
4. [Action Fields (bida_metric_g6_action)](#action-fields)
5. [Gold Fields (bida_metric_g6_gold)](#gold-fields)
6. [Table/Game Fields (bida_metric_g6_table)](#tablegame-fields)
7. [Ruby Fields (bida_metric_g6_ruby_in_game)](#ruby-fields)
8. [Logout Fields (bida_metric_g6_logout)](#logout-fields)
9. [Client Fields (bida_metric_g6_client)](#client-fields)
10. [IAA Ads Fields (zp_metric_bidamobile)](#iaa-ads-fields)
11. [Other Folders](#other-folders)
12. [User Segments](#user-segments)
13. [Game Constants](#game-constants)
14. [Payment Types](#payment-types)

---

## UID Column Positions

After semantic rename at load time, the `uid` column ALWAYS contains the real User ID in all folders. Use `pl.col("uid")` everywhere.

| Category | Raw UID position | Folders |
|---|---|---|
| A (field 1) | raw field 1 | bida_metric_g6_login, bida_metric_g6_register |
| B (field 1) | raw field 1 | bida_metric_g6_logout, bida_metric_g6_client |
| C (field 2) | raw field 2 | bida_metric_g6_action, gold, feature, club, ruby_in_game, skill, stick, table, cate_log_g6_tipgold |
| D (field 3) | raw field 3 | bida_metric_g6_event |
| E (field 1) | raw field 1 | zp_metric_bidamobile (IAA) |

---

## Login Fields

**Folder:** `bida_metric_g6_login` | **No-action folder** (load with `field_index=-1`) | Category A

This is the richest folder for user attributes. Use `load_first_user_action_dataframe` for one row per user.

| Column | Field Name | Type | Description |
|---|---|---|---|
| uid | userId | int | User ID |
| extra_1 | packNameToolCheat | string | Cheat tool package name (if detected) |
| extra_2 | numDayLastSupport | int | Days since last support gold |
| extra_3 | userSegment | string | Segment string (ps:X,rrs:Y,cls:Z,...) |
| extra_4 | gameVersion | int | Client version number |
| extra_5 | osPlatform | string | Android / iOS |
| extra_6 | osVersion | string | OS version string |
| extra_7 | deviceName | string | Device model name |
| extra_8 | connectionType | string | 3G / Wifi |
| extra_9 | level | int | Player level |
| extra_10 | exp | int | Experience points |
| extra_11 | ruby | bigint | Current diamonds (premium currency) |
| extra_12 | chargeRuby | bigint | Total diamonds ever charged |
| extra_13 | promoRuby | bigint | Promotional diamonds received |
| extra_14 | versionCode | int | App version code |
| extra_15 | isResult | int | 1=success, !1=failed login |
| extra_16 | currGold | bigint | Current gold balance |
| extra_17 | deviceId | string | Device identifier |
| extra_18 | location | string | Country code (VN, TH, ID, etc.) |
| extra_19 | packageName | string | App package name |
| extra_20 | createTime | bigint | Account creation timestamp (ms) |
| extra_21 | abTestVersion | string | A/B test group |
| extra_22 | totalCharge | string | Lifetime money spent |
| extra_23 | segmentMonthly | string | Monthly pay segment |
| extra_24 | md5Client | string | Client integrity hash |
| extra_25 | md5ClientIp | string | IP hash (anti-fraud, 20 chars) |

---

## Register Fields

**Folder:** `bida_metric_g6_register` | **No-action folder** (load with `field_index=-1`) | Category A

| Column | Field Name | Type | Description |
|---|---|---|---|
| uid | userId | int | New user ID |
| extra_1 | SERVER_ID | string | Server identifier |
| extra_2 | gameVersion | int | Game version at registration |
| extra_3 | osPlatform | string | Android / iOS |
| extra_4 | osVersion | string | OS version |
| extra_5 | deviceName | string | Device model |
| extra_6 | connectionType | string | 3G / Wifi |
| extra_7 | downloadSource | string | App store / distribution channel |
| extra_8 | thirdPartySource | string | Attribution (AppsFlyer, adjust, etc.) |
| extra_9 | isResult | int | 1=success |
| extra_10 | location | string | Country code |
| extra_11 | packageName | string | App package |
| extra_12 | deviceId | string | Device ID |

---

## Action Fields

**Folder:** `bida_metric_g6_action` | UID at `uid` (raw field 2) | Category C

43+ action types. Key actions for analytics:

### log_buy_item_by_paytype (Primary revenue action)
| Column | Field | Type | Description |
|---|---|---|---|
| extra_1 | SERVER_ID | string | Server ID |
| extra_2 | matchCount | int | Total matches played |
| extra_3 | userSegment | string | Segment string |
| extra_4 | rank | int | Player rank |
| extra_5 | paymentType | string | iap, sms, zalopay, atm, zing |
| extra_6 | itemInfo | string | Format: itemName,itemId[&weight],qty[,price] |
| extra_7 | grossNum | float | **Revenue amount** (cast to Float64!) |
| extra_8 | exactlyPayName | string | Exact payment method name |
| extra_9 | paySegment | string | Payment segment of user |

### log_gold_at_charge_ruby (Secondary payment)
Tracks gold received when player buys ruby.

### first_charge_of_user / re_charge_of_user
First-time and repeat purchase events — useful for conversion analysis.

### Other notable actions
- `login_failed_by_cheat` — Cheat detection at login
- `login_by_other_device` — Multi-device login
- `change_guest_account_success` — Guest → registered conversion
- `out_of_money_at_end_game` — Player ran out of gold (economy signal)
- `get_support_money` — Player received support gold
- `ab_test_*` — A/B test enrollment and results

---

## Gold Fields

**Folder:** `bida_metric_g6_gold` | UID at `uid` (raw field 2) | Category C

Primary action: all rows use `action_name` = source of gold change (e.g., the feature that caused the gold change).

| Column | Field | Type | Description |
|---|---|---|---|
| extra_1 | SERVER_ID | string | Server ID |
| extra_2 | _empty | string | Legacy empty field (always "") |
| extra_3 | userSegment | string | Segment |
| extra_4 | rank | int | Player rank |
| extra_5 | num | int | Gold change (+add, -subtract) |
| extra_6 | gold | bigint | Gold AFTER change |
| extra_7 | spendGold | bigint | Cumulative gold spent |
| extra_8 | beforeGold | bigint | Gold BEFORE change |
| extra_9 | socialType | string | fb, gg, apple, etc. |
| extra_10 | platform | int | IOS/Android |
| extra_11 | abTestVersion | int | Test group |
| extra_12 | location | string | Country code |
| extra_13 | packageName | string | App package |
| extra_14 | createTime | bigint | Account creation (ms) |
| extra_15 | param1 | string | Additional info (e.g., matchCountOnDay) |

---

## Table/Game Fields

**Folder:** `bida_metric_g6_table` | UID at `uid` (raw field 2) | Category C

17 action types. Key actions:

### tbl_end_game_of_user (Most important — match result per player)
Each row = one player's result in a completed match.

| Column | Field | Type | Description |
|---|---|---|---|
| extra_1 | SERVER_ID | string | Server ID |
| extra_2 | _empty | string | Legacy empty field |
| extra_3 | userSegment | string | Segment |
| extra_4 | rank | int | Player rank |
| extra_5 | channelId | string | Game channel |
| extra_6 | mode | string | Game mode: "1"=8ball, "3"=bigboss |
| extra_7 | roomId | string | Room ID |
| extra_8 | multi | string | Bet multiplier (2=x2, 3=x3...) |

### table_start_game / table_start_game_oppo
Match start events for each player.

### table_quick_play / table_find_room
Matchmaking events.

### Other actions
- `friend_combat_friend_quick` — Friend match
- `table_change_room` — Room switch
- `table_match_stat` — Match statistics
- `table_resume` — Reconnect to match

---

## Ruby Fields

**Folder:** `bida_metric_g6_ruby_in_game` | UID at `uid` (raw field 2) | Category C

### spendRuby
| Column | Field | Type | Description |
|---|---|---|---|
| extra_1 | fromAct | string | Source of ruby spending |
| extra_2 | beforeRuby | bigint | Ruby before transaction |
| extra_3 | -_numSpend | int | Ruby deducted (negative) |
| extra_4 | ruby | bigint | Ruby after transaction |
| extra_5 | totalRubyCharge | bigint | Lifetime ruby charged |
| extra_6 | userSegment | string | Segment |
| extra_7 | createTime | bigint | Account creation (ms) |
| extra_8 | matchCount | int | Total matches played |

### addRuby
| Column | Field | Type | Description |
|---|---|---|---|
| extra_1 | fromAct | string | Source of ruby |
| extra_3 | num | int | Ruby added |
| extra_4 | ruby | bigint | Ruby after |
| extra_11 | promoRet | string | Promo result code |

---

## Logout Fields

**Folder:** `bida_metric_g6_logout` | UID at `uid` (field 1) | Category B

6 action types: `user_logout`, `user_logout_data`, `user_week_data`, `user_month_data`, `user_all_life_data`, `user_skill_using`/`user_stick_storing`/`user_skill_storing`

Contains session summaries and player state snapshots. Fields similar to login (level, gold, ruby, segment) plus session-specific data (playingTime, session ID).

---

## Client Fields

**Folder:** `bida_metric_g6_client` | UID at `uid` (field 1) | Category B

Client-side UI interaction logs. Different column structure than other folders:
- col 0: time (`YYYY-MM-DD HH:MM:SS`, like other folders)
- col 1: userId
- col 2: groupName (feature group)
- col 3: featureName
- col 4: actionName
- col 5-23: mcc, deviceId, deviceModel, platform, location, packageName, socialType, isPaying, userSegment, isVip, param1-4, createTime, testGroup, currGold, currRuby, currEmerald

100+ composite actions across groups: offer_step, shop_log, tutorial_log, popup_log, event_action_log, stick_enhance_log, etc.

---

## IAA Ads Fields

**Folder:** `zp_metric_bidamobile` | UID at `uid` (raw field 1) | Category E | `action_name` at raw field 9 (`field_index=9`)

In-app advertising logs in the Portal ads scribe standard. The raw timestamp is epoch seconds; the server converts it to `YYYY-MM-DD HH:MM:SS` (UTC+7). `group_name` is always `Feature`. `AdWeight` rows have no user (empty `uid`), so cast `uid` with `strict=False`.

Base columns (same for every action):

| Column | Description |
|---|---|
| uid | User ID (empty on AdWeight) |
| username | Login name (e.g. `gg.xxx`, `fb.xxx`) |
| level | Rank |
| segmentInfo | userSegment string (`ps:...,ms:...`) |
| platformId | 1 = iOS, 2 = Android, 0 = other |
| abTestVersion | IAA A/B test: `inAppAdvertising_A`, `inAppAdvertising_B`, `no_test` |
| locate | Country code |

`extra_1`–`extra_11` are the same for every user action: gold, diamond, createTime (ms), totalRubyCharge, logTimeMs, deviceId, platform (`android`/`ios`), appVersion, packageName, partnerId, clientIp. Per-action fields start at `extra_12`:

| Action | Volume (12/11) | Key fields |
|---|---|---|
| `AdAssign` | ~2 rows/user/day | extra_12 group (A/B variant, empty when not in test), extra_13 eligible (1/0), extra_14 notEligibleReason (PAID_USER, NO_MEDIATION, LIB_OFF, NO_MARKET, NEW_USER, LIB_NOT_SUPPORTED, NO_CONFIG, NO_PROFILE), extra_15 configVersion |
| `AdDecision` | one per show opportunity | extra_12 placement (`bidamobile:it01`, `bidamobile:rw01`, ...), extra_13 decision (SHOW/SKIP), extra_14 skipReason, extra_16 adType (inter/rewarded), extra_17 mediation, extra_18 oppId, extra_19 placementShowCountToday, extra_20 context |
| `AdFlowTracking` | one per ad SDK step | extra_12 placement, extra_13 step (REQUEST, LOADED, LOAD_FAIL, ALL_FAILED, IMPRESSION, PAID, CLOSE, EARNED, CLICK), extra_14 adType, extra_15 mediation (max/admob), extra_16 adUnit, extra_17 errorCode, extra_19 durationMs (CLOSE), extra_20 **revenueMicros** (PAID only, revenue x 1,000,000), extra_21 currency (PAID only), extra_24 oppId, extra_27 isFallback, extra_29 market |
| `AdRewardGate` | one per rewarded claim | extra_12 result (UNLOCK_SSV, UNLOCK_NO_SSV, DENIED), extra_13 rewardType, extra_14 secondsFromEarned, extra_16 oppId |
| `AdInit` | one per SDK init step | extra_12 step (INIT_START, INIT_DONE, INIT_TIMEOUT, SAFE_MODE), extra_14 elapsedMs, extra_15 errorCode (ump/admob/max), extra_18 canRequestAds, extra_22 sdks, extra_25 initCountInDay |
| `AdWeight` | config snapshot, no user | extra_12 market, extra_13 platform, extra_14 placement, extra_18 adType, extra_19 mediation, extra_20 adUnit, extra_22 weight, extra_23 score |

Join keys: `oppId` links AdDecision (extra_18) → AdFlowTracking (extra_24) → AdRewardGate (extra_16) for one show.

Related rows in other folders: `bida_metric_g6_action` → `iaa_rw_support_grant` (gold paid for a rewarded view), `bida_metric_g6_event` → `iaa_opportunity`.

Run `get_schema(folder="zp_metric_bidamobile")` for every extra of every action.

---

## Other Folders

### bida_metric_g6_feature
80+ actions for feature engagement: achievements, arena, royal tour, races, friends, level system, segment changes. Category C, UID at `uid`.

### bida_metric_g6_event
60+ actions for seasonal events: dice rolls, competitions, euro bets, treasure hunting, slot machines, lucky tickets, etc. Category D, UID at `uid`.

### bida_metric_g6_club
34 actions for guild system: club creation, membership, fighting, building, daily quests, shop. Category C, UID at `uid`.

### bida_metric_g6_skill
11+ actions for skill system: upgrade, carving, equip/unequip, promote, inventory snapshots. Category C, UID at `uid`.

### bida_metric_g6_stick
16+ actions for cue stick system: upgrade, promote, gacha, pieces system, inventory. Category C, UID at `uid`.

### cate_log_g6_tipgold
4 actions for gold-tip bonuses during gameplay: playgame_endgame, playgame_eatstarhold, playgame_eat10hold, skill_gold_active. Category C, UID at `uid`.

---

## User Segments

Segment string format in login's `extra_3`: `"ps:dolphin,rrs:R2,cls:L3,ms:nonepay,chs:CO_1,gc:GC2,ge:GE1,bp:nonepay"`

Extract with: `pl.col("extra_3").str.extract(r"(?:^|,)XX:([^,]+)", 1)` where XX is the segment code.

| Code | Full Name | Values | Description |
|---|---|---|---|
| `ps` | PaySegment | nonepay, minnow, goldfish, dolphin, shark | Lifetime spending tier |
| `rrs` | RevenueRetentionSegment | R1, R2, R3 | Revenue retention risk level |
| `pnss` | PayNonSmsSegment | (varies) | Pay segment excluding SMS |
| `cls` | ChargeLevelSegment | L0, L1, L2, L3, L4 | Charge tier by amount |
| `ms` | MoneySegment | nonepay, lowspend, highspend | In-game currency spending |
| `chs` | ChurnSegment | CO_1, CO_2, CO_3, ... | Days since last active (churn risk) |
| `gc` | GCSegment | GC0, GC1, GC2, GC3, GC4, GC5 | Gold consumption level |
| `ge` | GESegment | GE0, GE1, GE2, GE3, GE4, GE5 | Gold earning level |
| `bp` | BPSegment | nonepay, lowpay, highpay | Bankruptcy risk (gold depletion) |

**Monthly variants:** Same codes with `_m` suffix (e.g., `ps_m:minnow`, `rrs_m:R1`). These are recalculated monthly.

**Hierarchy (most to least spending):** shark > dolphin > goldfish > minnow > nonepay

---

## Game Constants

### Game Modes (in table folder, `extra_6`)
| Mode Code | Name | Description |
|---|---|---|
| "1" | 8ball | Standard 8-ball pool (most popular) |
| "3" | bigboss | Competitive boss mode |
| Other codes | Various | Special/limited modes |

### Social Types
| Code | Platform |
|---|---|
| fb | Facebook |
| gg | Google |
| apple | Apple ID |
| guest | Guest account |

### Connection Types
| Value | Meaning |
|---|---|
| 3G | Mobile data |
| Wifi | WiFi connection |

---

## Payment Types

Used in `log_buy_item_by_paytype` action (`extra_5` = paymentType):

| Type | Description |
|---|---|
| iap | In-App Purchase (Google Play / App Store) |
| sms | SMS billing |
| zalopay | ZaloPay wallet |
| atm | ATM/bank transfer |
| zing | Zing credit/voucher |

**Revenue field:** `extra_7` = `grossNum` (cast to Float64). This is the gross transaction amount before platform fees.

**Item info format:** `extra_6` = `itemName,itemId[&itemWeight],itemQuantity[,itemPrice]`
