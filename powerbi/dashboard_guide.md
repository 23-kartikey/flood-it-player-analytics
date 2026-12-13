# Power BI Dashboard Build Guide

The Power BI file is intentionally created locally after the BigQuery exports have been generated and validated. Import the three processed CSVs produced by the Python pipeline:

- `data/processed/daily_activity.csv`
- `data/processed/user_summary.csv`
- `data/processed/level_progression.csv`

## Model

Use three fact-like tables at their documented grains. Do not directly join the daily table to the user table on date alone; that creates a many-to-many relationship and can inflate counts. For the starter report, use independent visuals from each table or create a dedicated Date table and one-to-many date relationships where appropriate.

## Suggested report pages

### 1. Product Overview

- KPI cards: distinct players, average DAU, total events, total sessions.
- Line chart: `activity_date` versus `active_users`.
- Column chart: `activity_date` versus `newly_observed_users` and `returning_observed_users`.
- Slicers: platform, country, device category (from `user_summary`).

### 2. Retention & Cohorts

- KPI cards for D1, D7, and D30 exact-day retention.
- Matrix: weekly cohort versus retention metric.
- Bar chart: D1/D7/D30 retention by platform or country.
- Always display eligible player counts beside retention percentages.

### 3. Gameplay Progression

- Bar chart: level completion rate by `level_identifier`.
- Bar chart: players started, completed, and failed by level.
- Table: level identifier, players started, players completed, players failed.
- Add a note that event mapping must be validated against the BigQuery event inventory.

### 4. Player Segments

- Compare average active days, events per player, sessions per player, and eligible D1/D7 retention by platform, country, and device category.
- Use minimum sample-size thresholds before highlighting small segment differences.
- Avoid causal language; these are observational comparisons.

## Example DAX measures

Assuming the imported tables keep their file names as table names:

```DAX
Total Players = DISTINCTCOUNT(user_summary[user_pseudo_id])

Average DAU = AVERAGE(daily_activity[active_users])

Total Events = SUM(daily_activity[event_count])

Total Sessions = SUM(daily_activity[session_count])

D1 Eligible Players = SUM(user_summary[eligible_d1])

D1 Retained Players = SUM(user_summary[retained_d1])

D1 Retention = DIVIDE([D1 Retained Players], [D1 Eligible Players])

D7 Eligible Players = SUM(user_summary[eligible_d7])

D7 Retained Players = SUM(user_summary[retained_d7])

D7 Retention = DIVIDE([D7 Retained Players], [D7 Eligible Players])

D30 Eligible Players = SUM(user_summary[eligible_d30])

D30 Retained Players = SUM(user_summary[retained_d30])

D30 Retention = DIVIDE([D30 Retained Players], [D30 Eligible Players])

Level Completion Rate = DIVIDE(
    SUM(level_progression[players_completed]),
    SUM(level_progression[players_started])
)
```

For overall retention cards, these DAX measures use the correct eligible denominator. For level progression, use `Level Completion Rate` in a visual grouped by level; summing distinct-player counts across multiple levels does not represent a unique-player rate across the entire game.

## Presentation checklist

- Show the observation date range and source name.
- Label retention as exact-day retention.
- Show eligible denominators next to retention rates.
- Display missing/unknown segment categories rather than hiding them without explanation.
- Include a note that source data is obfuscated.
- Cross-check key Power BI values against `reports/summary_metrics.json` and the exported CSVs.
- Do not publish screenshots containing fabricated or unvalidated numbers.
