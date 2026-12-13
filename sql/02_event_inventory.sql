-- AppPulse | 02 - Event and parameter inventory
-- Inspect these results before using the gameplay progression query.

-- A. Event names and volume
SELECT
  event_name,
  COUNT(*) AS event_count,
  COUNT(DISTINCT user_pseudo_id) AS distinct_players
FROM `firebase-public-project.analytics_153293282.events_*`
GROUP BY event_name
ORDER BY event_count DESC;

-- B. Event parameter keys and frequency by event name
SELECT
  e.event_name,
  ep.key AS parameter_key,
  COUNT(*) AS occurrences
FROM `firebase-public-project.analytics_153293282.events_*` AS e
CROSS JOIN UNNEST(e.event_params) AS ep
GROUP BY e.event_name, parameter_key
ORDER BY e.event_name, occurrences DESC;
