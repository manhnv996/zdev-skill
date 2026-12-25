# Analysis Recipes

Common game analytics workflows. Each recipe shows: the question, approach, tools to use, and how to interpret results.

## Table of Contents
1. [Revenue Drop Investigation](#1-revenue-drop-investigation)
2. [Churn Analysis](#2-churn-analysis)
3. [Whale/VIP Identification](#3-whalevip-identification)
4. [New User Onboarding Funnel](#4-new-user-onboarding-funnel)
5. [DAU Anomaly Investigation](#5-dau-anomaly-investigation)
6. [Player Segment Migration](#6-player-segment-migration)
7. [Game Economy Health](#7-game-economy-health)
8. [Game Mode Popularity](#8-game-mode-popularity)
9. [In-App Ads (IAA) Performance](#9-in-app-ads-iaa-performance)

---

## 1. Revenue Drop Investigation

**Question:** "Why did revenue drop this week?"

**Approach:** Narrow down the cause by breaking revenue into components — is it fewer payers, lower ARPU, or a specific payment channel?

**Step 1 — Confirm the drop and measure it:**
```
compare_periods(metric="revenue",
    period_a_start="2026-03-24", period_a_end="2026-03-30",
    period_b_start="2026-03-31", period_b_end="2026-04-06")
```
Check: Is it revenue, paying_users, or both?

**Step 2 — Break down by segment:**
```
compute_revenue(date_start="2026-03-24", date_end="2026-04-06", group_by="segment")
```
Which segment dropped? Whales (shark/dolphin) matter most for revenue.

**Step 3 — Break down by payment type:**
```
compute_revenue(date_start="2026-03-24", date_end="2026-04-06", group_by="pay_type")
```
If one pay_type (iap, sms, zalopay) dropped while others didn't, it's likely a payment infrastructure issue, not a game issue.

**Step 4 — Check DAU (was there fewer players overall?):**
```
compare_periods(metric="dau",
    period_a_start="2026-03-24", period_a_end="2026-03-30",
    period_b_start="2026-03-31", period_b_end="2026-04-06")
```

**Step 5 — Deep dive with custom code if needed:**
Load `log_buy_item_by_paytype` actions and analyze by itemInfo to see which items stopped selling.

**Interpretation:**
- Revenue down + DAU stable = conversion/monetization problem (check offers, events, shop)
- Revenue down + DAU down = acquisition/retention problem (check new user flow, marketing)
- Revenue down in one pay_type only = payment channel issue (check with payment team)
- Revenue down in one segment only = targeted event/offer ended

---

## 2. Churn Analysis

**Question:** "Which players churned and why?"

**Approach:** Identify players who stopped logging in, then trace their last days of activity to find patterns.

**Step 1 — Find churned users (custom analysis):**
Use `batch_aggregate` to find users who logged in 14+ days ago but not in the last 7 days.

```
sources_json: [{"folder": "bida_metric_g6_login", "filters": [["l", -1, []]], "name_prefix": ""}]
date range: last 21 days

per_day_code:
df = get_dataframe(current_date, 'l')
uids = df.filter(pl.col('uid').cast(pl.Int64) > 0).select('uid').unique()
set_output('uids', uids)

final_code:
# Users active 8-21 days ago but NOT in last 7 days
all_results = get_all_daily_results('uids')
dates = get_dates()
recent_dates = sorted(dates)[-7:]
old_dates = sorted(dates)[:-7]
recent = all_results.filter(pl.col('_date').is_in(recent_dates)).select('uid').unique()
old = all_results.filter(pl.col('_date').is_in(old_dates)).select('uid').unique()
churned = old.join(recent, on='uid', how='anti')
set_output('result', churned.head(200))
```

**Step 2 — Trace churned users' last activity:**
```
trace_user_journey(uids="<top 20 churned UIDs>", date_start=<their last active week>, date_end=<last active date + 2>)
```

**Step 3 — Compare churned vs retained:**
Set target user set to churned UIDs, load their login data, analyze segments. Then compare with retained users.

**Interpretation:**
- Churned users mostly low-gold → ran out of currency, need better economy design
- Churned users stopped after losing streaks → matchmaking issue
- Churned users from specific platform/location → regional issue or device compatibility
- Churned users were mostly new (level < 5) → onboarding problem

---

## 3. Whale/VIP Identification

**Question:** "Who are our top spenders and what do they do?"

**Step 1 — Identify top spenders:**
```
batch_aggregate over 30 days on bida_metric_g6_action, filter log_buy_item_by_paytype

per_day_code:
df = get_dataframe(current_date, 'pay')
result = (df.group_by('uid')
    .agg(pl.col('extra_7').cast(pl.Float64).sum().alias('revenue')))
set_output('rev', result)

final_code:
d = get_all_daily_results('rev')
top = d.group_by('uid').agg(pl.col('revenue').sum()).sort('revenue', descending=True).head(100)
set_output('result', top)
```

**Step 2 — Focus on whales:**
```
set_target_user_set(text="<top 50 UIDs from step 1>")
```

**Step 3 — Analyze their behavior:**
- Load login data → check segments, levels, play frequency
- Load table data → what game modes do they play?
- Load gold data → how do they earn/spend gold?
- Load skill/stick data → what equipment do they use?

**Step 4 — Trace a few whales:**
```
trace_user_journey(uids="<top 5 whale UIDs>", date_start="...", date_end="...")
```

**Interpretation:**
- Whales who play 8ball exclusively → protect that mode's economy
- Whales who engage with events → events drive whale spending
- Whales with high skill/stick activity → equipment system monetizes well
- Whale concentration: if top 10 = 50%+ revenue → high revenue risk

---

## 4. New User Onboarding Funnel

**Question:** "Where do new users drop off?"

**Step 1 — Basic funnel:**
```
funnel_analysis(date_start="2026-04-01", date_end="2026-04-07",
    steps='[
        {"folder":"bida_metric_g6_register","action":"","label":"Register"},
        {"folder":"bida_metric_g6_login","action":"","label":"First Login"},
        {"folder":"bida_metric_g6_table","action":"tbl_end_game_of_user","label":"First Match"},
        {"folder":"bida_metric_g6_table","action":"tbl_end_game_of_user","label":"Second Match"},
        {"folder":"bida_metric_g6_action","action":"log_buy_item_by_paytype","label":"First Payment"}
    ]')
```

**Step 2 — Compare by platform:**
Run the same funnel with `set_target_user_set` for Android-only vs iOS-only registrations.

**Step 3 — Check tutorial completion (if client logs available):**
Load `bida_metric_g6_client` and filter for `tutorial__end_step` actions.

**Interpretation:**
- Register → Login < 80% → Technical issue (app crash, slow load)
- Login → First Match < 60% → Tutorial/UX problem
- First Match → Second Match < 40% → First game experience is bad (too hard, too easy, matchmaking)
- Match → Payment < 5% → Normal for F2P; if < 1%, monetization needs work

---

## 5. DAU Anomaly Investigation

**Question:** "DAU suddenly dropped/spiked — what happened?"

**Step 1 — Confirm and locate the anomaly:**
```
compute_trend(metric="dau", date_start="2026-03-15", date_end="2026-04-07")
```

**Step 2 — Break down by dimensions:**
```
compute_dau(date_start="2026-03-28", date_end="2026-04-07", group_by="platform")
compute_dau(date_start="2026-03-28", date_end="2026-04-07", group_by="segment")
compute_dau(date_start="2026-03-28", date_end="2026-04-07", group_by="location")
```
Which dimension shows the anomaly? Platform = technical issue. Location = regional event/outage. Segment = game economy issue.

**Step 3 — Check new users:**
```
compare_periods(metric="new_users",
    period_a_start=<normal week>, period_a_end=...,
    period_b_start=<anomaly week>, period_b_end=...)
```

**Step 4 — Check gameplay:**
```
compare_periods(metric="matches", ...)
```

**Interpretation:**
- DAU drop + new users stable = retention problem (existing players leaving)
- DAU drop + new users drop = acquisition problem (marketing, app store)
- DAU drop in one platform only = app update bug, OS compatibility
- DAU spike = marketing campaign, viral event, bot wave (check if bots filtered)

---

## 6. Player Segment Migration

**Question:** "Are players moving between payment segments over time?"

**Step 1 — Get segment distribution at two time points:**
Use `batch_aggregate` or `load_first_user_action_dataframe` for two dates.

```python
# For each date, load first login and extract pay_segment
df = get_dataframe(date, 'first_login')
segments = (df
    .filter(pl.col('uid').cast(pl.Int64) > 0)
    .with_columns(pl.col('extra_3').str.extract(r'(?:^|,)ps:([^,]+)', 1).alias('ps'))
    .group_by('ps').agg(pl.col('uid').n_unique().alias('users')))
set_output('seg', segments)
```

**Step 2 — Track individual migration:**
Load first logins for both periods, join on uid, compare segments.

```python
# After loading both periods
old = get_dataframe(date_old, 'first_login').select('uid', pl.col('extra_3').alias('old_seg'))
new = get_dataframe(date_new, 'first_login').select('uid', pl.col('extra_3').alias('new_seg'))
migration = old.join(new, on='uid', how='inner')
# Extract and compare pay segments
```

**Interpretation:**
- minnow → dolphin growth = healthy monetization
- dolphin → minnow decline = whales reducing spend (alarm)
- Large nonepay pool stable = monetization not converting free players

---

## 7. Game Economy Health

**Question:** "Is the gold economy balanced?"

**Step 1 — Gold flow analysis:**
Use `batch_aggregate` on `bida_metric_g6_gold` to track daily earn vs spend.

```python
per_day_code:
df = get_dataframe(current_date, 'gold')
df = df.filter(pl.col('uid').cast(pl.Int64) > 0)
num = df.select(pl.col('extra_5').cast(pl.Float64).alias('num'))
earned = num.filter(pl.col('num') > 0).select(pl.col('num').sum().alias('earned'))
spent = num.filter(pl.col('num') < 0).select(pl.col('num').sum().abs().alias('spent'))
set_output('flow', pl.DataFrame({
    'earned': [earned.item() if earned.height > 0 else 0],
    'spent': [spent.item() if spent.height > 0 else 0]
}))
```

**Step 2 — Gold sources breakdown:**
Group by `action_name` (field 3) in gold folder to see which actions generate/consume most gold.

**Step 3 — Player gold reserves:**
From login data, check `extra_16` (currGold) distribution across segments.

**Interpretation:**
- Earn >> Spend = gold inflation, players accumulate too much (devalues gold purchases)
- Spend >> Earn = gold deflation, players run out (frustration, but drives monetization)
- Healthy ratio: earn/spend between 0.9-1.3 (slight inflation is normal in F2P)
- Top gold source is table games = core loop drives economy (good)
- Top gold source is events/gifts = economy depends on events (risky)

---

## 8. Game Mode Popularity

**Question:** "Which game modes are most popular and trending?"

**Step 1 — Overall stats by game mode:**
```
compute_gameplay_stats(date_start="2026-03-01", date_end="2026-04-07", group_by="game_mode")
```
Game modes: 8ball (mode "1"), bigboss (mode "3"), other modes.

**Step 2 — Trend by mode:**
```
compute_trend(metric="matches", date_start="2026-03-01", date_end="2026-04-07", group_by="game_mode")
```

**Step 3 — Player overlap between modes:**
Custom analysis: load table data, group by uid, check which modes each player plays.

```python
df = get_dataframe(date, 'games')
# Get players per mode
by_mode = (df
    .filter(pl.col('uid').cast(pl.Int64) > 0)
    .group_by('uid', 'extra_6')  # uid, game_mode
    .agg(pl.len().alias('matches')))
```

**Interpretation:**
- 8ball dominant (70%+) = core mode, protect it
- bigboss growing = competitive players engaged
- One mode declining = check recent balance changes, rewards
- High overlap = players enjoy variety (good retention signal)
- Low overlap = modes serve different audiences (segment accordingly)

---

## 9. In-App Ads (IAA) Performance

**Question:** "How did ads do today? Who sees ads, how many impressions, how much ad revenue?"

Folder `zp_metric_bidamobile` (Category E, `field_index=9`). Field map: `references/schema-reference.md` → IAA Ads Fields. No quick-answer tool covers IAA.

**Step 1 — Load all IAA actions in ONE call:**
```
load_dataframe(date="2026-11-12", folder="zp_metric_bidamobile",
    filters_json='[["assign", 9, ["AdAssign"]], ["decision", 9, ["AdDecision"]], ["flow", 9, ["AdFlowTracking"]], ["gate", 9, ["AdRewardGate"]]]')
```

**Step 2 — One execute_python, five outputs:**
```python
D = "2026-11-12"
u = pl.col("uid").cast(pl.Int64, strict=False)

# 1. Eligibility: last AdAssign row per user (AdAssign repeats ~2x per user per day)
a = get_dataframe(D, "assign").filter(u > 0).sort("timestamp").unique("uid", keep="last")
set_output("eligibility", a.group_by(
    pl.col("extra_13").alias("eligible"), pl.col("extra_14").alias("reason"))
    .agg(pl.len().alias("users")).sort("users", descending=True))

# 2. Show / skip decisions per placement
d = get_dataframe(D, "decision")
set_output("decisions", d.group_by(
    pl.col("extra_12").alias("placement"), pl.col("extra_13").alias("decision"),
    pl.col("extra_14").alias("skipReason"))
    .agg(pl.len().alias("rows"), u.n_unique().alias("users")).sort("placement", "decision"))

# 3. Ad flow funnel per ad type (inter | rewarded)
f = get_dataframe(D, "flow")
steps = ["REQUEST", "LOADED", "ALL_FAILED", "IMPRESSION", "CLICK", "CLOSE", "EARNED"]
set_output("funnel", f.group_by(pl.col("extra_14").alias("adType")).agg(
    [(pl.col("extra_13") == s).sum().alias(s) for s in steps]))

# 4. Ad revenue and eCPM: revenueMicros (extra_20) is set on PAID rows only
set_output("revenue", f.group_by(
    pl.col("extra_14").alias("adType"), pl.col("extra_15").alias("mediation"))
    .agg((pl.col("extra_13") == "IMPRESSION").sum().alias("impressions"),
         (pl.col("extra_20").cast(pl.Float64, strict=False).sum() / 1e6).alias("revenue"),
         pl.col("extra_21").drop_nulls().first().alias("currency"),
         u.filter(pl.col("extra_13") == "IMPRESSION").n_unique().alias("viewers"))
    .with_columns((pl.col("revenue") / pl.col("impressions") * 1000).alias("ecpm")))

# 5. Rewarded gate: EARNED on the client vs gold actually unlocked on the server
g = get_dataframe(D, "gate")
set_output("reward_gate", g.group_by(pl.col("extra_12").alias("result"))
    .agg(pl.len().alias("rows"), u.n_unique().alias("users")))
```

**Step 3 — Multi-day:** use `batch_aggregate` with the same filters in `sources_json` (`{"folder": "zp_metric_bidamobile", "filters": [...]}`) and the code above as `per_day_code`, with `D` replaced by `current_date`. In `final_code`, read `get_all_daily_results('revenue')`, sum `impressions`/`revenue` per adType and recompute eCPM from the sums (never average daily eCPMs). Unique-user counts cannot be summed across days.

**Interpretation:**
- `eligibility`: most users are excluded by design (`PAID_USER`). Large `NO_MEDIATION` / `NO_MARKET` = config gap for a market or platform. `LIB_OFF` = IAA turned off for that user (e.g. control A/B group; check base column `abTestVersion`).
- Fill rate = `LOADED / REQUEST`. Ads are preloaded, so `IMPRESSION / LOADED` is low by design — compare `IMPRESSION` with AdDecision `SHOW` instead.
- Rewarded `SHOW` means the offer was allowed; the user still chooses to watch, so rewarded impressions sit well below SHOW.
- `EARNED` (client) should match `UNLOCK_SSV` (server). Many `DENIED` = claim/receipt problem; `UNLOCK_NO_SSV` = paid without a receipt (shadow mode).
- `ALL_FAILED` with errorCode `MEDIATION_OFF` most likely means the mediation is switched off in config rather than an SDK failure; numeric errorCodes are SDK errors.
- Revenue is the SDK-reported estimate in `currency` (USD), not settled revenue.
