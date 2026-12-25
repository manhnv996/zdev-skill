# Advanced Patterns

Detailed patterns for batch processing, cross-folder analysis, error recovery, and memory optimization.

## Table of Contents
1. [batch_aggregate Patterns](#batch_aggregate-patterns)
2. [Cross-Folder Analysis](#cross-folder-analysis)
3. [Error Recovery Guide](#error-recovery-guide)
4. [Memory Optimization](#memory-optimization)
5. [Target User Set Workflows](#target-user-set-workflows)

---

## batch_aggregate Patterns

Use `batch_aggregate` when analyzing 5+ days. It loads one day at a time to avoid OOM.

### Structure
```
sources_json: [{...}]      # What to load
per_day_code: ...           # Run for EACH day (must produce small aggregates)
final_code: ...             # Run ONCE after all days (combine results)
```

### Single Folder: Daily Unique Players by Location
```
sources_json: [{"folder": "bida_metric_g6_login", "filters": [["logins", -1, []]]}]

per_day_code:
df = get_dataframe(current_date, 'logins')
df = df.filter(pl.col('uid').cast(pl.Int64) > 0)
result = df.group_by('extra_18').agg(pl.col('uid').n_unique().alias('users'))
result = result.rename({'extra_18': 'location'})
set_output('by_loc', result)

final_code:
d = get_all_daily_results('by_loc')
result = d.group_by('location').agg(
    pl.col('users').mean().round(0).alias('avg_daily_users'))
set_output('result', result.sort('avg_daily_users', descending=True).head(50))
```

### Multi-Folder: Login vs Paying Users
When using multiple folders, `name_prefix` is REQUIRED. DataFrame names become `{prefix}_{filter_name}`.

```
sources_json: [
  {"folder": "bida_metric_g6_login", "filters": [["l", -1, []]], "name_prefix": "login"},
  {"folder": "bida_metric_g6_action", "filters": [["pay", 1, ["log_buy_item_by_paytype"]]], "name_prefix": "act"}
]

per_day_code:
login_df = get_dataframe(current_date, 'login_l')
pay_df = get_dataframe(current_date, 'act_pay')
dau = login_df.filter(pl.col('uid').cast(pl.Int64) > 0).select('uid').n_unique()
payers = pay_df.select('uid').n_unique()
revenue = pay_df.select(pl.col('extra_7').cast(pl.Float64).sum().alias('rev')).item()
set_output('s', pl.DataFrame({'dau': [dau], 'payers': [payers], 'revenue': [revenue]}))

final_code:
d = get_all_daily_results('s')
set_output('result', d)
```

### Multi-Folder: Cross-Join Players and Gold
```
sources_json: [
  {"folder": "bida_metric_g6_login", "filters": [["l", -1, []]], "name_prefix": "login"},
  {"folder": "bida_metric_g6_gold", "filters": [["g", -1, []]], "name_prefix": "gold"}
]

per_day_code:
login_df = get_dataframe(current_date, 'login_l')
gold_df = get_dataframe(current_date, 'gold_g')
# First login per user for segment info
first_login = (login_df
    .filter(pl.col('uid').cast(pl.Int64) > 0)
    .sort('timestamp')
    .group_by('uid').first()
    .select('uid', pl.col('extra_3').alias('segment')))
# Gold earned per user
gold_sum = (gold_df
    .filter(pl.col('uid').cast(pl.Int64) > 0)
    .filter(pl.col('extra_5').cast(pl.Float64) > 0)
    .group_by('uid')
    .agg(pl.col('extra_5').cast(pl.Float64).sum().alias('gold_earned')))
# Join
joined = first_login.join(gold_sum, on='uid', how='inner')
set_output('daily', joined)

final_code:
d = get_all_daily_results('daily')
set_output('result', d)
```

### Key Rules for batch_aggregate
- `per_day_code` MUST produce small aggregated results (counts, sums, group_by). Raw rows will exceed memory.
- Single source: `name_prefix` optional, DF names = filter names
- Multiple sources: `name_prefix` REQUIRED, DF names = `{prefix}_{filter_name}`
- `skip_errors=true` to continue when a date has missing/corrupt data
- Max 62-day span per call
- `final_code` API: `get_all_daily_results(name)` adds `_date` column, `get_daily_result(date, name)`, `get_dates()`

---

## Cross-Folder Analysis

### Pattern: Join Login Attributes with Activity Data

Load login (for user attributes) + another folder (for activity), join on UID.

```python
# Step 1: Load first login for user attributes
load_first_user_action_dataframe(date="2026-04-01",
    folder="bida_metric_g6_login", name="first_login",
    field_index=-1, field_value="")

# Step 2: Load activity data (e.g., table games)
load_dataframe(date="2026-04-01", folder="bida_metric_g6_table",
    filters_json='[["games", 1, ["tbl_end_game_of_user"]]]')

# Step 3: Join in execute_python
login = get_dataframe("2026-04-01", "first_login")
games = get_dataframe("2026-04-01", "games")

# Extract segment from login
login_attrs = (login
    .filter(pl.col("uid").cast(pl.Int64) > 0)
    .with_columns(
        pl.col("extra_3").str.extract(r"(?:^|,)ps:([^,]+)", 1).alias("pay_segment"),
        pl.col("extra_5").alias("platform"))
    .select("uid", "pay_segment", "platform"))

# Count games per user
game_counts = (games
    .filter(pl.col("uid").cast(pl.Int64) > 0)
    .group_by("uid")
    .agg(pl.len().alias("matches")))

# Join: games enriched with user attributes
result = game_counts.join(login_attrs, on="uid", how="left")
# Now analyze: avg matches by segment, platform, etc.
summary = result.group_by("pay_segment").agg(
    pl.col("matches").mean().alias("avg_matches"),
    pl.col("uid").n_unique().alias("players"))
set_output("result", summary)
```

### Pattern: Revenue + Gameplay Correlation

Check if more matches correlates with more spending.

```python
# Load revenue and table data for same date
# In execute_python:
revenue = get_dataframe(date, "pay")
games = get_dataframe(date, "games")

spend_per_user = (revenue
    .group_by("uid")
    .agg(pl.col("extra_7").cast(pl.Float64).sum().alias("total_spend")))

matches_per_user = (games
    .filter(pl.col("uid").cast(pl.Int64) > 0)
    .group_by("uid")
    .agg(pl.len().alias("match_count")))

corr = spend_per_user.join(matches_per_user, on="uid", how="inner")
set_output("correlation", corr)
```

---

## Error Recovery Guide

### Common Errors and Fixes

| Error | Cause | Fix |
|---|---|---|
| `DateValidationError: date out of range` | Date outside available log range | Call `get_server_info` to check `min_date`/`max_date` |
| `SessionLimitError: max dataframes reached` | More than 20 loaded DataFrames | `unload_dataframe` unused ones first |
| `SessionLimitError: memory limit exceeded` | Session > 2048 MB | Unload data, use `sample_rate`, or use `batch_aggregate` |
| `SecurityError: blocked import` | Code uses non-allowlisted import | Only use: pl, math, datetime, re, json, collections, itertools, functools, statistics |
| `SecurityError: underscore name` | Code uses `_name` or `__attr__` | Remove all underscore-prefixed names |
| `ExecutionTimeoutError` | Code took > 300 seconds | Optimize code: filter early, reduce data size |
| `No data for date` | Log files missing for that date | Check `get_server_info` for available range; use `skip_errors=true` in batch_aggregate |
| `DataFrame not found` | Wrong name or date in get_dataframe | Check exact name used in load_dataframe filters_json |
| `Output limit exceeded` | More than 5 set_output calls | Combine outputs or reduce to 5 |
| `Truncated output` | DataFrame > 10,000 rows | Aggregate or filter before set_output |

### Recovery Strategies

**Memory pressure:**
1. Check `get_server_info` → see current memory usage and loaded DataFrames
2. Unload DataFrames you no longer need
3. Use `sample_rate=0.1` for exploration (loads ~10% of data)
4. Switch to `batch_aggregate` for multi-day analysis
5. Use `set_target_user_set` to narrow population

**Code validation errors:**
1. Always call `validate_python(code)` before `execute_python`
2. Fix all errors at once (validate returns ALL errors)
3. Common fix: remove underscore names, cast strings, add set_output

**Missing data:**
1. Call `get_server_info` to check available date range
2. Use `skip_errors=true` in `batch_aggregate` to skip missing dates
3. Check both `log/` and `backup_log/` directories (loader handles this automatically)

---

## Memory Optimization

### Limits
| Resource | Limit |
|---|---|
| DataFrames per session | 20 |
| Memory per session | 2,048 MB (2 GB) |
| Rows per DataFrame | 6,000,000 |
| Date range (load_dataframe / most tools) | 90 days |
| batch_aggregate date span | 62 days |
| Result rows per output | 10,000 |
| Outputs per execute_python | 5 |
| Execution timeout | 300 seconds |
| Batch per-day timeout | 180 seconds |
| Batch final timeout | 180 seconds |
| Server-wide memory | 16,384 MB (16 GB) |
| Concurrent sessions | 25 |

### Best Practices

1. **Use `sample_rate` for exploration:** `load_dataframe(..., sample_rate=0.1)` loads ~10% — enough to understand data structure and test code.

2. **Unload when done:** `unload_dataframe(date="2026-04-01")` or `unload_dataframe(name="logins")`. Don't hoard DataFrames.

3. **Use `batch_aggregate` for 5+ days:** It doesn't cache raw data — loads, processes, frees each day.

4. **Filter at load time:** Use specific filters in `filters_json` to load only the actions you need. Loading an entire folder without filtering wastes memory.

5. **Use `set_target_user_set`:** When analyzing a specific group (whales, churned users, etc.), set the target user set FIRST. All subsequent loads are pre-filtered.

6. **Check before loading:** `get_server_info` shows current memory usage and loaded DataFrames. Plan your loads accordingly.

7. **Aggregate early in execute_python:** Don't hold raw DataFrames in intermediate variables. Aggregate (group_by, filter) as early as possible.

---

## Target User Set Workflows

### Basic Workflow
```
1. set_target_user_set(text="uid1 uid2 uid3 ...")
2. load_dataframe(...)  # Auto-filtered to target UIDs
3. execute_python(...)  # Analyze
4. clear_target_user_set()  # Restore full population
```

### Advanced: Multi-Step Identification
```
1. Load full population data (game table, revenue)
2. execute_python → identify interesting UIDs (top spenders, churned, etc.)
3. set_target_user_set(text=<identified UIDs>)
4. Load other folders (login, gold, skill, stick) → now filtered
5. Analyze player-specific patterns efficiently
6. clear_target_user_set() when done
```

### Compatibility Rules
- Each loaded DataFrame records which user set was active (`target_uid_set_id`)
- `target_uid_set_id: null` = full data, compatible with any user set
- If you change the user set, previously loaded filtered DataFrames are stale
- After `clear_target_user_set()`, unload and reload any DataFrames that were loaded with a user set

### Example: Whale Deep Dive
```python
# Step 1: Find whales from revenue data (full population)
load_dataframe(date="2026-04-01", folder="bida_metric_g6_action",
    filters_json='[["pay", 1, ["log_buy_item_by_paytype"]]]')
# execute_python to get top 50 spender UIDs

# Step 2: Focus on whales
set_target_user_set(text="12345 67890 ...")

# Step 3: Load multiple folders — all filtered to whales only
load_dataframe(date="2026-04-01", folder="bida_metric_g6_login",
    filters_json='[["logins", -1, []]]')
load_dataframe(date="2026-04-01", folder="bida_metric_g6_gold",
    filters_json='[["gold", -1, []]]')
load_dataframe(date="2026-04-01", folder="bida_metric_g6_table",
    filters_json='[["games", 1, ["tbl_end_game_of_user"]]]')

# Step 4: Analyze whale behavior across all dimensions
# execute_python with cross-folder joins

# Step 5: Cleanup
clear_target_user_set()
```
