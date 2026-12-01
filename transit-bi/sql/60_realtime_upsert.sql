-- Transform: one realtime snapshot (psa.rt_stage_*) -> raw history + facts.
-- Run by pipeline/collect_realtime.py inside one transaction after every download.
--
-- Rule: a stop event keeps the LAST forecast we saw for it. Once the train has passed
-- the stop, the feed stops changing it, so that value is our best "actual delay".

DROP TABLE IF EXISTS tmp_rt_trip;

-- timetable version used for each trip: the newest loaded version that contains the trip
CREATE TEMP TABLE tmp_rt_trip AS
SELECT DISTINCT ON (d.trip_id) d.trip_id, d.trip_key, d.feed_version, d.route_id
FROM dwh.dim_trip d
WHERE d.trip_id IN (SELECT DISTINCT trip_id FROM psa.rt_stage_trip)
ORDER BY d.trip_id, d.feed_version DESC;

-- 1) raw history of every forecast
INSERT INTO psa.rt_stop_update
SELECT * FROM psa.rt_stage_stop;

-- 2) stop events
INSERT INTO dwh.fact_stop_event AS f (
    trip_id, start_date, stop_sequence, date_key, hour_key, stop_key, route_key, trip_key,
    planned_arrival_utc, planned_departure_utc, arrival_delay_s, departure_delay_s,
    stop_status, trip_status, first_snapshot_utc, last_snapshot_utc, n_snapshots)
SELECT DISTINCT ON (s.trip_id, s.start_date, s.stop_sequence)
       s.trip_id,
       s.start_date,
       s.stop_sequence,
       to_char(s.start_date, 'YYYYMMDD')::int,
       (coalesce(ts.departure_offset_s, ts.arrival_offset_s) / 3600 % 24)::smallint,
       ds.stop_key,
       dr.route_key,
       t.trip_key,
       (s.start_date::timestamp + make_interval(secs => ts.arrival_offset_s))   AT TIME ZONE 'Europe/Berlin',
       (s.start_date::timestamp + make_interval(secs => ts.departure_offset_s)) AT TIME ZONE 'Europe/Berlin',
       s.arrival_delay_s,
       s.departure_delay_s,
       s.stop_status,
       s.trip_status,
       s.snapshot_utc,
       s.snapshot_utc,
       1
FROM psa.rt_stage_stop s
JOIN tmp_rt_trip t ON t.trip_id = s.trip_id
LEFT JOIN dwh.trip_schedule ts
       ON ts.feed_version = t.feed_version AND ts.trip_id = s.trip_id AND ts.stop_sequence = s.stop_sequence
LEFT JOIN dwh.dim_stop  ds ON ds.stop_id  = coalesce(ts.stop_id, s.stop_id)
LEFT JOIN dwh.dim_route dr ON dr.route_id = t.route_id
WHERE s.stop_sequence IS NOT NULL
ORDER BY s.trip_id, s.start_date, s.stop_sequence, s.snapshot_utc DESC
ON CONFLICT (trip_id, start_date, stop_sequence) DO UPDATE
SET arrival_delay_s   = coalesce(EXCLUDED.arrival_delay_s,   f.arrival_delay_s),
    departure_delay_s = coalesce(EXCLUDED.departure_delay_s, f.departure_delay_s),
    stop_status       = EXCLUDED.stop_status,
    trip_status       = EXCLUDED.trip_status,
    last_snapshot_utc = EXCLUDED.last_snapshot_utc,
    n_snapshots       = f.n_snapshots + 1
WHERE EXCLUDED.last_snapshot_utc > f.last_snapshot_utc;

-- 3) trip days (also catches fully cancelled trips that have no stop updates)
INSERT INTO dwh.fact_trip_day AS f (
    trip_id, start_date, date_key, route_key, trip_key, trip_status, n_stop_updates,
    first_snapshot_utc, last_snapshot_utc, n_snapshots)
SELECT DISTINCT ON (s.trip_id, s.start_date)
       s.trip_id,
       s.start_date,
       to_char(s.start_date, 'YYYYMMDD')::int,
       dr.route_key,
       t.trip_key,
       s.trip_status,
       s.n_stop_updates,
       s.snapshot_utc,
       s.snapshot_utc,
       1
FROM psa.rt_stage_trip s
JOIN tmp_rt_trip t ON t.trip_id = s.trip_id
LEFT JOIN dwh.dim_route dr ON dr.route_id = t.route_id
ORDER BY s.trip_id, s.start_date, s.snapshot_utc DESC
ON CONFLICT (trip_id, start_date) DO UPDATE
SET trip_status       = EXCLUDED.trip_status,
    n_stop_updates    = EXCLUDED.n_stop_updates,
    last_snapshot_utc = EXCLUDED.last_snapshot_utc,
    n_snapshots       = f.n_snapshots + 1
WHERE EXCLUDED.last_snapshot_utc > f.last_snapshot_utc;

DROP TABLE IF EXISTS tmp_rt_trip;
