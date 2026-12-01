-- Data-quality checks, run hourly by pipeline/maintenance.py.
-- Each row: check_name, severity ('error' fails the job -> GitHub emails you), failed_rows, description.

SELECT 'no_snapshot_last_30min' AS check_name, 'error' AS severity,
       CASE WHEN coalesce(max(snapshot_utc), '-infinity'::timestamptz) < now() - interval '30 minutes'
            THEN 1 ELSE 0 END AS failed_rows,
       'The realtime collector has not loaded a snapshot in the last 30 minutes' AS description
FROM ops.etl_log WHERE job = 'collect_realtime' AND status = 'ok'

UNION ALL
SELECT 'collection_gaps_24h', 'warning',
       count(*) FILTER (WHERE n < 10),
       'Hours in the last 24 h with fewer than 10 of 12 expected snapshots'
FROM (SELECT h.hour_start,
             (SELECT count(*) FROM ops.etl_log l
              WHERE l.job = 'collect_realtime' AND l.status = 'ok'
                AND l.snapshot_utc >= h.hour_start
                AND l.snapshot_utc <  h.hour_start + interval '1 hour') AS n
      FROM generate_series(date_trunc('hour', now()) - interval '24 hours',
                           date_trunc('hour', now()) - interval '1 hour',
                           interval '1 hour') AS h(hour_start)) x

UNION ALL
SELECT 'timetable_expiring', 'warning',
       CASE WHEN coalesce(max(valid_to), '-infinity'::date) < current_date + 7 THEN 1 ELSE 0 END,
       'The newest loaded timetable ends within 7 days - the weekly load may be failing'
FROM dwh.dim_feed_version

UNION ALL
SELECT 'trip_without_schedule', 'error', count(*),
       'Trips in dim_trip that have no planned stops in trip_schedule'
FROM dwh.dim_trip t
WHERE NOT EXISTS (SELECT 1 FROM dwh.trip_schedule s
                  WHERE s.feed_version = t.feed_version AND s.trip_id = t.trip_id)

UNION ALL
SELECT 'stop_event_without_schedule', 'warning', count(*),
       'Stop events whose trip_id + stop_sequence is not in the timetable (no planned time)'
FROM dwh.fact_stop_event
WHERE planned_arrival_utc IS NULL AND planned_departure_utc IS NULL

UNION ALL
SELECT 'stop_event_without_stop', 'warning', count(*),
       'Stop events whose stop is missing from dim_stop'
FROM dwh.fact_stop_event WHERE stop_key IS NULL

UNION ALL
SELECT 'stop_event_without_route', 'warning', count(*),
       'Stop events whose line is missing from dim_route'
FROM dwh.fact_stop_event WHERE route_key IS NULL

UNION ALL
SELECT 'delay_out_of_range', 'warning', count(*),
       'Delays below -60 min or above +6 h (probably wrong data)'
FROM dwh.fact_stop_event
WHERE arrival_delay_s   NOT BETWEEN -3600 AND 21600
   OR departure_delay_s NOT BETWEEN -3600 AND 21600;
