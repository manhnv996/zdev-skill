---
name: query-bida-data
description: "Query Bida billiards game data via bida_metric MCP server. Use PROACTIVELY for ANY question about: DAU, revenue, ARPU, ARPPU, retention, gameplay, player behavior, churn, segments, payments, gold/ruby economy, funnels, user journeys, trends, period comparisons, in-app ads (IAA). Triggers on \"bida\", \"billiards\", \"game data\", \"player\", \"DAU\", \"revenue\", \"retention\", \"funnel\", \"churn\", \"IAA\", \"ads\", \"ad revenue\", \"eCPM\", \"quảng cáo\".\n"
---

# Bida Metric MCP — Quick Guide

Query Bida game data via bida_metric MCP (24 tools). Prefer quick-answer tools; only read `references/bida-details.md` when doing custom Polars analysis.

## Decision Tree

| Question | Tool |
|---|---|
| DAU / active users | `compute_dau` |
| Revenue / PU / ARPPU | `compute_revenue` (add `include_dau=true` for ARPU) |
| Retention cohort | `compute_retention` |
| Matches / gameplay | `compute_gameplay_stats` |
| Trend direction | `compute_trend` |
| Period A vs B | `compare_periods` |
| User timeline | `trace_user_journey` |
| Conversion funnel | `funnel_analysis` |
| In-app ads (IAA): eligibility, impressions, fill rate, ad revenue, eCPM | `load_dataframe(folder="zp_metric_bidamobile")` + `execute_python` — recipe 9 in `references/analysis-recipes.md` |
| Custom single-day | `load_dataframe` + `execute_python` |
| Custom multi-day (5+) | `batch_aggregate` |
| Clear cached metric results | `clear_cache` |
| Server health / loaded DFs | `get_server_info` |
| Perf stats / memory usage | `get_performance_stats` |

All quick-answer tools accept `date_start`, `date_end` (YYYY-MM-DD) and optional `group_by`.

## Result Cache (per-day disk cache)

`compute_dau`, `compute_revenue`, `compute_gameplay_stats`, `compute_trend` cache per-day aggregates to disk. Subsequent range queries only reload missing dates.

- Bypass for a single call: pass `use_cache=false`.
- Today's date is never cached (logs still being written).
- Target user set isolates cache per-session — changing the user set triggers recomputation.
- Clear via `clear_cache(date=..., date_start=..., date_end=..., all_cache=true)`.

## group_by options

- `compute_dau`: segment, platform, location
- `compute_revenue`: segment, pay_type, location
- `compute_gameplay_stats`: game_mode, segment, location
- `compute_trend` / `compare_periods`: group_by only works for `dau`

## Critical Rules (for custom analysis only)

1. All columns are Utf8 — cast before arithmetic: `pl.col("x").cast(pl.Float64)`
2. Exclude bots: `pl.col("uid").cast(pl.Int64) > 0`
3. For user attributes, use `load_first_user_action_dataframe` (login folder)
4. Batch all filters per date+folder in ONE `load_dataframe` call
5. `execute_python` MUST call `set_output(name, df)`
6. Cat C folders (action/gold/table/...): `field_index=1`; Cat D (event): `field_index=2`; Cat E (IAA, `zp_metric_bidamobile`): `field_index=9`; login/register: `field_index=-1`

## Segment & Location columns vary by folder

See `references/bida-details.md` for the full per-folder column map, all 15 folders schema, segment key parsing, and execute_python sandbox details.

## Quick Examples

```
compute_dau(date_start="2026-03-21", date_end="2026-03-29", group_by="location")
compute_revenue(date_start="2026-03-21", date_end="2026-03-29", group_by="location")  # basic: revenue, paying_users, arppu
compute_revenue(date_start="2026-03-21", date_end="2026-03-29", include_dau=true)     # full: + dau, arpu, paying_rate
compute_retention(cohort_start="2026-03-01", cohort_end="2026-03-07")
```

## Export Results

After ANY query, save results to `query_results/{metric}_{date_range}.csv` and tell the user the path. For execute_python TSV output, convert tabs to commas.

## When to Read References

| Need | File |
|---|---|
| Folder schemas, field indices, segment codes, location columns, execute_python API | `references/bida-details.md` |
| Complete field details per folder, segment codes, game constants, payment types | `references/schema-reference.md` |
| Investigation workflow, analysis recipes | `references/analysis-recipes.md` |
| batch_aggregate patterns, cross-folder joins | `references/advanced-patterns.md` |
