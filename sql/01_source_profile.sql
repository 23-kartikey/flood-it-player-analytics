-- AppPulse | 01 - Source profile
-- Run against the public Flood-It! Firebase / Google Analytics export.
-- This confirms the event count, pseudonymous player count, and date coverage.

SELECT
  COUNT(*) AS event_count,
  COUNT(DISTINCT user_pseudo_id) AS pseudonymous_player_count,
  COUNT(DISTINCT event_date) AS observed_day_count,
  MIN(event_date) AS first_event_date_yyyymmdd,
  MAX(event_date) AS last_event_date_yyyymmdd,
  COUNTIF(user_pseudo_id IS NULL) AS events_missing_user_pseudo_id,
  COUNTIF(event_name IS NULL OR event_name = '') AS events_missing_event_name
FROM `firebase-public-project.analytics_153293282.events_*`;
