# Data Dictionary

The source is Google's public Flood-It! Firebase / Google Analytics event export. The raw BigQuery schema is event-level and includes nested `event_params`. The SQL in this repository transforms it into three CSV exports for the local Python pipeline.

## Export: `daily_activity.csv`

**Grain:** one row per observed calendar date.

| Column | Meaning |
|---|---|
| `activity_date` | Date parsed from source `event_date` (`YYYYMMDD`). |
| `active_users` | Distinct `user_pseudo_id` values with at least one event that day. |
| `event_count` | Number of source events that day after excluding rows without a player ID or valid date. |
| `session_count` | Distinct player + `ga_session_id` combinations that day; events without a session ID are excluded. |
| `newly_observed_users` | Players whose first observed event in this sample occurred on that date. |
| `returning_observed_users` | Players whose first observed date is earlier than that date. |

## Export: `user_summary.csv`

**Grain:** one row per `user_pseudo_id`.

| Column | Meaning |
|---|---|
| `user_pseudo_id` | Pseudonymous player identifier from the source. |
| `first_observed_date` | Earliest event date available for this player in the sample; not necessarily install date. |
| `platform` | Source platform value. |
| `country` | First non-null country observed for the player. |
| `device_category` | First non-null device category observed for the player. |
| `event_count` | Number of events associated with the player. |
| `active_days` | Number of distinct observed event dates for the player. |
| `sessions` | Distinct non-null `ga_session_id` values for the player. |
| `retained_d1`, `retained_d7`, `retained_d30` | 1 when the player had at least one event exactly 1, 7, or 30 days after first observed date; otherwise 0. |
| `eligible_d1`, `eligible_d7`, `eligible_d30` | 1 when the dataset observation end date is at least 1, 7, or 30 days after the player's first observed date. |

Retention should always use the eligible flag as the denominator filter. A player who has not had enough time to reach a return window is not a non-returning player.

## Export: `level_progression.csv`

**Grain:** one row per extracted level identifier.

| Column | Meaning |
|---|---|
| `level_identifier` | Level value extracted from the event parameter keys configured in `05_export_level_progression.sql`. |
| `players_started` | Distinct players with the configured level-start event for that level. |
| `players_completed` | Distinct players with the configured level-complete event who also appear in the start set for that level. |
| `players_failed` | Distinct players with the configured level-fail event who also appear in the start set for that level. |

The event names and level parameter keys are candidate mappings. Validate them with `02_event_inventory.sql` and update `05_export_level_progression.sql` if the source uses different names. The SQL intersects completion/failure players with the level-start set so the output rates use the started-player denominator.
