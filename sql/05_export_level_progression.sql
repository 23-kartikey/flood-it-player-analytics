-- AppPulse | 05 - Gameplay level progression export
-- Export query results as data/raw/level_progression.csv.
-- IMPORTANT: First inspect sql/02_event_inventory.sql.
-- If the source uses different event names or parameter keys, update the literals below.
-- Default candidate events: level_start, level_complete, level_fail.
-- Grain: one row per level identifier. Completed/failed players are counted only
-- when that player also appears in the level-start set for that same level.

WITH gameplay_events AS (
  SELECT
    user_pseudo_id,
    event_name,
    (SELECT COALESCE(
       value.string_value,
       CAST(value.int_value AS STRING),
       CAST(value.double_value AS STRING)
     )
     FROM UNNEST(event_params)
     WHERE key IN ('level_name', 'level', 'level_id', 'level_number')
     ORDER BY CASE key
       WHEN 'level_name' THEN 1
       WHEN 'level' THEN 2
       WHEN 'level_id' THEN 3
       WHEN 'level_number' THEN 4
       ELSE 5
     END
     LIMIT 1) AS level_identifier
  FROM `firebase-public-project.analytics_153293282.events_*`
  WHERE user_pseudo_id IS NOT NULL
    AND event_name IN ('level_start', 'level_complete', 'level_fail')
),
valid_events AS (
  SELECT DISTINCT level_identifier, user_pseudo_id, event_name
  FROM gameplay_events
  WHERE level_identifier IS NOT NULL
),
started AS (
  SELECT level_identifier, user_pseudo_id
  FROM valid_events
  WHERE event_name = 'level_start'
),
completed AS (
  SELECT level_identifier, user_pseudo_id
  FROM valid_events
  WHERE event_name = 'level_complete'
),
failed AS (
  SELECT level_identifier, user_pseudo_id
  FROM valid_events
  WHERE event_name = 'level_fail'
)
SELECT
  s.level_identifier,
  COUNT(*) AS players_started,
  COUNTIF(c.user_pseudo_id IS NOT NULL) AS players_completed,
  COUNTIF(f.user_pseudo_id IS NOT NULL) AS players_failed
FROM started AS s
LEFT JOIN completed AS c USING (level_identifier, user_pseudo_id)
LEFT JOIN failed AS f USING (level_identifier, user_pseudo_id)
GROUP BY s.level_identifier
ORDER BY SAFE_CAST(s.level_identifier AS INT64), s.level_identifier;
