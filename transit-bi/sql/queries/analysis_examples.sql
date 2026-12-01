-- Example analysis queries for the report. Run them in DBeaver / pgAdmin against the warehouse.
-- All of them read the mart layer (or dwh), never psa.

-- 1. Ten most delayed stations (at least 50 stop events), completed stops only
SELECT station_name, stop_events, avg_delay_min, on_time_pct, delayed_5min_pct
FROM mart.station_reliability
WHERE stop_events >= 50
ORDER BY avg_delay_min DESC
LIMIT 10;

-- 2. Worst lines by share of stops delayed 5+ minutes
SELECT line_name, agency_name, stop_events, on_time_pct, delayed_5min_pct, skipped_pct
FROM mart.route_reliability
WHERE stop_events >= 100
ORDER BY delayed_5min_pct DESC
LIMIT 10;

-- 3. Peak vs off-peak on weekdays
SELECT time_band,
       sum(stop_events)                                               AS stop_events,
       round(sum(avg_delay_min * stop_events) / sum(stop_events), 2)  AS avg_delay_min,
       round(sum(on_time_pct * stop_events) / sum(stop_events), 1)    AS on_time_pct
FROM mart.hourly_profile
WHERE day_type = 'Weekday'
GROUP BY time_band
ORDER BY avg_delay_min DESC;

-- 4. Delay build-up along a trip: average delay by position on the route
SELECT stop_sequence,
       count(*)                       AS stop_events,
       round(avg(delay_s) / 60.0, 2)  AS avg_delay_min
FROM mart.v_stop_event
WHERE is_completed AND NOT is_skipped AND stop_sequence <= 30
GROUP BY stop_sequence
ORDER BY stop_sequence;

-- 5. Daily trend of on-time performance
SELECT full_date, weekday_name, stop_events, avg_delay_min, on_time_pct, skipped_pct
FROM mart.kpi_daily
ORDER BY full_date;

-- 6. Forecast evolution: how the predicted delay of one stop changed snapshot by snapshot
--    (raw history, kept 7 days). Uses the stop event seen in the most snapshots.
WITH pick AS (
    SELECT trip_id, start_date, stop_sequence
    FROM dwh.fact_stop_event
    ORDER BY n_snapshots DESC, last_snapshot_utc DESC
    LIMIT 1
)
SELECT u.trip_id, u.stop_sequence, u.snapshot_utc, u.arrival_delay_s, u.departure_delay_s, u.stop_status
FROM psa.rt_stop_update u
JOIN pick p USING (trip_id, start_date, stop_sequence)
ORDER BY u.snapshot_utc;

-- 7. Planned vs observed: share of planned trips per day that appeared in the realtime feed
SELECT sd.service_date,
       count(*)                                   AS planned_trips,
       count(f.trip_id)                           AS trips_seen_in_realtime,
       round(100.0 * count(f.trip_id) / count(*), 1) AS seen_pct
FROM dwh.service_day sd
JOIN dwh.dim_trip t      ON t.feed_version = sd.feed_version AND t.service_id = sd.service_id
LEFT JOIN dwh.fact_trip_day f ON f.trip_id = t.trip_id AND f.start_date = sd.service_date
WHERE sd.service_date BETWEEN (SELECT min(start_date) FROM dwh.fact_trip_day)
                          AND (SELECT max(start_date) FROM dwh.fact_trip_day)
GROUP BY sd.service_date
ORDER BY sd.service_date;

-- 8. Data collection health: hours with missing snapshots
SELECT hour_utc, snapshots, coverage_pct
FROM mart.collection_health
WHERE coverage_pct < 100
ORDER BY hour_utc DESC;
