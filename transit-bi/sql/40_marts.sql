-- Data marts: views the dashboard (Power BI) and the report read.
-- KPI definitions (our project's definitions - state them in the report):
--   delay        = arrival delay, or departure delay at the first stop; missing values are
--                  filled forward from the previous stop of the same trip (GTFS-RT rule)
--   on time      = delay < 5 minutes (300 s); skipped stops are not counted as on time or late
--   skipped      = stop marked SKIPPED, or the whole trip CANCELED
--   completed    = planned time + delay is in the past (future forecasts are not final yet)

DROP VIEW IF EXISTS mart.v_stop_event CASCADE;
-- these two do not depend on v_stop_event, so CASCADE above does not remove them
DROP VIEW IF EXISTS mart.trip_status_daily, mart.collection_health;

CREATE VIEW mart.v_stop_event AS
WITH base AS (
    SELECT f.*,
           coalesce(f.arrival_delay_s, f.departure_delay_s) AS reported_delay_s
    FROM dwh.fact_stop_event f
), grouped AS (
    SELECT b.*,
           count(b.reported_delay_s) OVER (PARTITION BY b.trip_id, b.start_date
                                           ORDER BY b.stop_sequence) AS fill_group
    FROM base b
), filled AS (
    SELECT gr.*,
           max(gr.reported_delay_s) OVER (PARTITION BY gr.trip_id, gr.start_date, gr.fill_group) AS delay_s
    FROM grouped gr
)
SELECT fl.trip_id,
       fl.start_date,
       fl.stop_sequence,
       fl.date_key,
       fl.hour_key,
       d.full_date,
       d.weekday_name,
       d.iso_weekday,
       d.day_type,
       d.is_public_holiday,
       h.hour_label,
       h.time_band,
       s.stop_id,
       s.stop_name,
       s.station_name,
       s.stop_lat,
       s.stop_lon,
       s.in_bw,
       r.route_id,
       r.line_name,
       r.agency_name,
       t.origin_stop_name,
       t.destination_stop_name,
       fl.planned_arrival_utc,
       fl.planned_departure_utc,
       fl.arrival_delay_s,
       fl.departure_delay_s,
       fl.delay_s,
       round(fl.delay_s / 60.0, 2) AS delay_min,
       fl.stop_status,
       fl.trip_status,
       (fl.stop_status = 'SKIPPED' OR fl.trip_status = 'CANCELED') AS is_skipped,
       CASE WHEN fl.stop_status = 'SKIPPED' OR fl.trip_status = 'CANCELED' OR fl.delay_s IS NULL THEN NULL
            ELSE fl.delay_s < 300 END AS is_on_time,
       CASE WHEN fl.stop_status = 'SKIPPED' OR fl.trip_status = 'CANCELED' OR fl.delay_s IS NULL THEN NULL
            ELSE fl.delay_s >= 300 END AS is_delayed_5min,
       coalesce(fl.planned_arrival_utc, fl.planned_departure_utc)
           + make_interval(secs => coalesce(fl.delay_s, 0)) < now() AS is_completed,
       fl.last_snapshot_utc,
       fl.n_snapshots
FROM filled fl
LEFT JOIN dwh.dim_date  d ON d.date_key  = fl.date_key
LEFT JOIN dwh.dim_hour  h ON h.hour_key  = fl.hour_key
LEFT JOIN dwh.dim_stop  s ON s.stop_key  = fl.stop_key
LEFT JOIN dwh.dim_route r ON r.route_key = fl.route_key
LEFT JOIN dwh.dim_trip  t ON t.trip_key  = fl.trip_key;

-- Daily KPI cards / trend line
CREATE VIEW mart.kpi_daily AS
SELECT full_date,
       weekday_name,
       day_type,
       count(*)                                                     AS stop_events,
       count(DISTINCT trip_id)                                      AS trips,
       round(avg(delay_s) FILTER (WHERE NOT is_skipped) / 60.0, 2)  AS avg_delay_min,
       round(100.0 * avg(is_on_time::int), 1)                       AS on_time_pct,
       round(100.0 * avg(is_delayed_5min::int), 1)                  AS delayed_5min_pct,
       round(100.0 * avg(is_skipped::int), 1)                       AS skipped_pct
FROM mart.v_stop_event
WHERE is_completed AND in_bw
GROUP BY full_date, weekday_name, day_type;

-- Reliability per line
CREATE VIEW mart.route_reliability AS
SELECT line_name,
       agency_name,
       count(*)                                                     AS stop_events,
       count(DISTINCT trip_id || start_date::text)                  AS trip_days,
       round(avg(delay_s) FILTER (WHERE NOT is_skipped) / 60.0, 2)  AS avg_delay_min,
       round(100.0 * avg(is_on_time::int), 1)                       AS on_time_pct,
       round(100.0 * avg(is_delayed_5min::int), 1)                  AS delayed_5min_pct,
       round(100.0 * avg(is_skipped::int), 1)                       AS skipped_pct
FROM mart.v_stop_event
WHERE is_completed AND in_bw
GROUP BY line_name, agency_name;

-- Reliability per station (all platforms of a station together), with coordinates for a map
CREATE VIEW mart.station_reliability AS
SELECT station_name,
       round(avg(stop_lat)::numeric, 5)                             AS lat,
       round(avg(stop_lon)::numeric, 5)                             AS lon,
       count(*)                                                     AS stop_events,
       count(DISTINCT line_name)                                    AS lines,
       round(avg(delay_s) FILTER (WHERE NOT is_skipped) / 60.0, 2)  AS avg_delay_min,
       round(100.0 * avg(is_on_time::int), 1)                       AS on_time_pct,
       round(100.0 * avg(is_delayed_5min::int), 1)                  AS delayed_5min_pct,
       round(100.0 * avg(is_skipped::int), 1)                       AS skipped_pct
FROM mart.v_stop_event
WHERE is_completed AND in_bw
GROUP BY station_name;

-- Delay by day type and hour (peak vs off-peak)
CREATE VIEW mart.hourly_profile AS
SELECT day_type,
       hour_key,
       hour_label,
       time_band,
       count(*)                                                     AS stop_events,
       round(avg(delay_s) FILTER (WHERE NOT is_skipped) / 60.0, 2)  AS avg_delay_min,
       round(100.0 * avg(is_on_time::int), 1)                       AS on_time_pct,
       round(100.0 * avg(is_delayed_5min::int), 1)                  AS delayed_5min_pct
FROM mart.v_stop_event
WHERE is_completed AND in_bw
GROUP BY day_type, hour_key, hour_label, time_band;

-- Cancelled trips per day and line
CREATE VIEW mart.trip_status_daily AS
SELECT d.full_date,
       r.line_name,
       count(*)                                                     AS trips_seen,
       count(*) FILTER (WHERE f.trip_status = 'CANCELED')           AS trips_cancelled,
       round(100.0 * avg((f.trip_status = 'CANCELED')::int), 1)     AS cancelled_pct
FROM dwh.fact_trip_day f
LEFT JOIN dwh.dim_date  d ON d.date_key  = f.date_key
LEFT JOIN dwh.dim_route r ON r.route_key = f.route_key
GROUP BY d.full_date, r.line_name;

-- Data collection health: 12 snapshots per hour expected (one every 5 minutes)
CREATE VIEW mart.collection_health AS
SELECT date_trunc('hour', snapshot_utc)                             AS hour_utc,
       count(*)                                                     AS snapshots,
       round(100.0 * count(*) / 12, 1)                              AS coverage_pct,
       sum((details ->> 'stop_rows')::int)                          AS stop_rows_loaded
FROM ops.etl_log
WHERE job = 'collect_realtime' AND status = 'ok'
GROUP BY 1;
