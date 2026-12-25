# Bida Metric — Detailed Reference

Read this only when quick-answer tools don't fit and you need custom `load_dataframe` + `execute_python` analysis.

## The 15 Log Folders

| Folder | Cat | No-Action | Key Data |
|---|---|---|---|
| `bida_metric_g6_login` | A | Yes | Logins, segment, platform, location, level, gold, ruby |
| `bida_metric_g6_register` | A | Yes | New registrations |
| `bida_metric_g6_logout` | B | No | Session summaries, player state snapshots |
| `bida_metric_g6_client` | B | No | Client UI events |
| `bida_metric_g6_action` | C | No | Revenue (`log_buy_item_by_paytype`), account actions |
| `bida_metric_g6_gold` | C | No | Gold earn/spend |
| `bida_metric_g6_table` | C | No | Game match start/end (`tbl_end_game_of_user`) |
| `bida_metric_g6_feature` | C | No | Feature usage, achievements, arena |
| `bida_metric_g6_event` | D | No | Seasonal events, promotions |
| `bida_metric_g6_club` | C | No | Guild/club |
| `bida_metric_g6_ruby_in_game` | C | No | Ruby spend/earn |
| `bida_metric_g6_skill` | C | No | Skill system |
| `bida_metric_g6_stick` | C | No | Cue stick |
| `cate_log_g6_tipgold` | C | No | Gold-tip bonuses |
| `zp_metric_bidamobile` | E | No | In-app ads (IAA): eligibility, show/skip decisions, ad flow steps, ad revenue |

## field_index by Category

| Cat | action_name field_index | No-action | Folders |
|---|---|---|---|
| A | -1 | -1 | login, register |
| B | 4 | N/A | logout, client |
| C | **1** | -1 | action, gold, table, feature, club, ruby_in_game, skill, stick, tipgold |
| D | **2** | -1 | event |
| E | **9** | -1 | zp_metric_bidamobile (IAA) |

Cat E has 10 base columns: `timestamp, uid, username, level, segmentInfo, platformId, abTestVersion, locate, group_name, action_name`, then `extra_1...`. The raw timestamp is epoch seconds; the server converts it to `YYYY-MM-DD HH:MM:SS` (UTC+7) like every other folder.

After semantic rename, `uid` column always contains real User ID. Use `pl.col("uid")` everywhere.

## Segment Column Per Folder

| Folder | Segment Column |
|---|---|
| login, action, gold, table | `extra_3` |
| ruby_in_game | `extra_6` |
| client | `extra_9` |
| event, club | `extra_11` |
| skill, feature | `extra_15` |
| stick, tipgold | `extra_16` |
| logout | `extra_20` |
| zp_metric_bidamobile (IAA) | `segmentInfo` (base column) |

Segment string format: `"ps:dolphin,rrs:R2,cls:L3,ms:nonepay,..."`

Parse with regex:
```python
pl.col("extra_3").str.extract(r"(?:^|,)ps:([^,]+)", 1).alias("pay_segment")
```

Keys: `ps` (PaySegment: shark > dolphin > goldfish > minnow > nonepay), `rrs` (RetentionRisk), `chs` (ChurnSegment).

## Location Column Per Folder

| Folder | Location Column |
|---|---|
| login | `extra_18` |
| register | `extra_10` |
| action | `extra_13` |
| gold | `extra_12` |
| table | `extra_13` |
| ruby_in_game | `extra_15` |
| client | `extra_5` |
| logout | `extra_15` |
| event | `extra_9` |
| club | `extra_9` |
| feature | `extra_13` |
| skill | `extra_12` |
| stick | `extra_13` |
| tipgold | `extra_14` |
| zp_metric_bidamobile (IAA) | `locate` (base column) |

## Core Workflow

```
1. get_server_info       -> health check, date range
2. get_schema(folder=X)  -> field indices
3. load_dataframe        -> load filtered data (batch ALL filters!)
4. execute_python        -> Polars, MUST set_output(name, df)
5. unload_dataframe      -> free memory
```

Batch filters example:
```
load_dataframe(date="2026-04-01", folder="bida_metric_g6_action",
    filters_json='[["revenue", 1, ["log_buy_item_by_paytype"]], ["gold_charge", 1, ["log_gold_at_charge_ruby"]]]')
```

## execute_python Sandbox

- Modules: `pl` (polars), `math`, `datetime`, `re`, `json`, `collections`, `itertools`, `functools`, `statistics`
- API: `get_dataframe(date, name)`, `set_output(name, df)`, `get_output(name)`, `get_output_names()`, `get_output_limit()`
- Limits: 5 outputs max, 10k rows each, 300s timeout, 5000 code chars
- Blocked: file I/O, networking, `exec`/`eval`, `_`-prefixed names
- Pre-check with `validate_python(code)` to catch errors

Example — top gold earners:
```python
df = get_dataframe("2026-04-01", "gold")
result = (df
    .filter(pl.col("uid").cast(pl.Int64) > 0)
    .filter(pl.col("extra_5").cast(pl.Float64) > 0)
    .group_by("uid")
    .agg(pl.col("extra_5").cast(pl.Float64).sum().alias("total_gold"))
    .sort("total_gold", descending=True).head(100))
set_output("top_earners", result)
```

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Arithmetic on strings | Cast to Int64/Float64 |
| Counting bots | Filter `uid > 0` (cast first) |
| Duplicate load same date+folder | Batch filters |
| Wrong field_index for Cat C | Use `1` not `3` |
| Missing `set_output()` | Required in execute_python |
| Multi-login skewing segments | Use `load_first_user_action_dataframe` |
| Memory exceeded | Unload, sample, or batch_aggregate |
| IAA `uid` empty (`AdWeight` rows) | Cast with `strict=False`: `pl.col("uid").cast(pl.Int64, strict=False) > 0` |
| IAA extras mean different things per action | Always filter one action first; `extra_12` is `placement` in AdDecision but `group` in AdAssign |
