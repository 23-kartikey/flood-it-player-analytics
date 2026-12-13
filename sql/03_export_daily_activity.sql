-- AppPulse | 03 - Daily activity export
-- Export query results as data/raw/daily_activity.csv.
-- Grain: one row per event_date.

WITH base_events AS (
  SELECT
    PARSE_DATE('%Y%m%d', event_date) AS activity_date,
    user_pseudo_id,
    event_name,
    (SELECT value.int_value
     FROM UNNEST(event_params)
     WHERE key = 'ga_session_id'
     LIMIT 1) AS ga_session_id
  FROM `firebase-public-project.analytics_153293282.events_*`
  WHERE user_pseudo_id IS NOT NULL
    AND event_date IS NOT NULL
    AND REGEXP_CONTAINS(event_date, r'^\d{8}$')
),
first_observed AS (
  SELECT
    user_pseudo_id,
    MIN(activity_date) AS first_observed_date
  FROM base_events
  GROUP BY user_pseudo_id
)
SELECT
  e.activity_date,
  COUNT(DISTINCT e.user_pseudo_id) AS active_users,
  COUNT(*) AS event_count,
  COUNT(DISTINCT IF(
    e.ga_session_id IS NOT NULL,
    CONCAT(e.user_pseudo_id, ':', CAST(e.ga_session_id AS STRING)),
    NULL
  )) AS session_count,
  COUNT(DISTINCT IF(f.first_observed_date = e.activity_date, e.user_pseudo_id, NULL))
    AS newly_observed_users,
  COUNT(DISTINCT IF(f.first_observed_date < e.activity_date, e.user_pseudo_id, NULL))
    AS returning_observed_users
FROM base_events AS e
JOIN first_observed AS f USING (user_pseudo_id)
GROUP BY e.activity_date
ORDER BY e.activity_date;
