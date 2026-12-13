-- AppPulse | 04 - Player-level summary and exact-day retention flags
-- Export query results as data/raw/user_summary.csv.
-- Grain: one row per user_pseudo_id.
-- First observed event date is used as the cohort anchor; it is not asserted to be install date.

WITH base_events AS (
  SELECT
    user_pseudo_id,
    PARSE_DATE('%Y%m%d', event_date) AS event_day,
    event_name,
    platform,
    geo.country AS country,
    device.category AS device_category,
    (SELECT value.int_value
     FROM UNNEST(event_params)
     WHERE key = 'ga_session_id'
     LIMIT 1) AS ga_session_id
  FROM `firebase-public-project.analytics_153293282.events_*`
  WHERE user_pseudo_id IS NOT NULL
    AND event_date IS NOT NULL
    AND REGEXP_CONTAINS(event_date, r'^\d{8}$')
),
dataset_bounds AS (
  SELECT MAX(event_day) AS observation_end_date
  FROM base_events
),
player_first_seen AS (
  SELECT
    user_pseudo_id,
    MIN(event_day) AS first_observed_date
  FROM base_events
  GROUP BY user_pseudo_id
),
player_events AS (
  SELECT
    e.user_pseudo_id,
    f.first_observed_date,
    ANY_VALUE(e.platform) AS platform,
    ARRAY_AGG(e.country IGNORE NULLS ORDER BY e.event_day LIMIT 1)[SAFE_OFFSET(0)] AS country,
    ARRAY_AGG(e.device_category IGNORE NULLS ORDER BY e.event_day LIMIT 1)[SAFE_OFFSET(0)] AS device_category,
    COUNT(*) AS event_count,
    COUNT(DISTINCT e.event_day) AS active_days,
    COUNT(DISTINCT IF(e.ga_session_id IS NOT NULL, CAST(e.ga_session_id AS STRING), NULL))
      AS sessions,
    MAX(IF(DATE_DIFF(e.event_day, f.first_observed_date, DAY) = 1, 1, 0)) AS retained_d1,
    MAX(IF(DATE_DIFF(e.event_day, f.first_observed_date, DAY) = 7, 1, 0)) AS retained_d7,
    MAX(IF(DATE_DIFF(e.event_day, f.first_observed_date, DAY) = 30, 1, 0)) AS retained_d30
  FROM base_events AS e
  JOIN player_first_seen AS f USING (user_pseudo_id)
  GROUP BY e.user_pseudo_id, f.first_observed_date
)
SELECT
  p.user_pseudo_id,
  p.first_observed_date,
  p.platform,
  p.country,
  p.device_category,
  p.event_count,
  p.active_days,
  p.sessions,
  p.retained_d1,
  p.retained_d7,
  p.retained_d30,
  IF(DATE_ADD(p.first_observed_date, INTERVAL 1 DAY) <= b.observation_end_date, 1, 0)
    AS eligible_d1,
  IF(DATE_ADD(p.first_observed_date, INTERVAL 7 DAY) <= b.observation_end_date, 1, 0)
    AS eligible_d7,
  IF(DATE_ADD(p.first_observed_date, INTERVAL 30 DAY) <= b.observation_end_date, 1, 0)
    AS eligible_d30
FROM player_events AS p
CROSS JOIN dataset_bounds AS b
ORDER BY p.first_observed_date, p.user_pseudo_id;
