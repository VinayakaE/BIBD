-- PSA = data exactly as delivered. Every GTFS column is text; casting happens in 30_timetable_to_dwh.sql.
-- The gtfs_* tables hold the most recently loaded timetable version (truncated before each weekly load).

CREATE TABLE IF NOT EXISTS psa.gtfs_agency (
    feed_version text, agency_id text, agency_name text, agency_url text,
    agency_timezone text, agency_lang text
);
CREATE TABLE IF NOT EXISTS psa.gtfs_routes (
    feed_version text, route_id text, agency_id text, route_short_name text,
    route_long_name text, route_type text, route_color text, route_text_color text
);
CREATE TABLE IF NOT EXISTS psa.gtfs_trips (
    feed_version text, trip_id text, route_id text, service_id text,
    trip_headsign text, direction_id text
);
CREATE TABLE IF NOT EXISTS psa.gtfs_stop_times (
    feed_version text, trip_id text, stop_sequence text, stop_id text,
    arrival_time text, departure_time text, pickup_type text, drop_off_type text
);
CREATE TABLE IF NOT EXISTS psa.gtfs_stops (
    feed_version text, stop_id text, stop_name text, stop_lat text, stop_lon text,
    location_type text, parent_station text, platform_code text
);
-- stops whose coordinates lie inside the exact Baden-Wuerttemberg outline (filled by load_timetable.py)
CREATE TABLE IF NOT EXISTS psa.bw_stop (
    feed_version text, stop_id text
);
CREATE TABLE IF NOT EXISTS psa.gtfs_calendar (
    feed_version text, service_id text,
    monday text, tuesday text, wednesday text, thursday text, friday text, saturday text, sunday text,
    start_date text, end_date text
);
CREATE TABLE IF NOT EXISTS psa.gtfs_calendar_dates (
    feed_version text, service_id text, date text, exception_type text
);

-- Realtime staging: one snapshot at a time, already reduced to trips in our timetable.
CREATE UNLOGGED TABLE IF NOT EXISTS psa.rt_stage_stop (
    snapshot_utc            timestamptz,
    trip_id                 text,
    start_date              date,
    trip_status             text,
    stop_sequence           int,
    stop_id                 text,
    stop_status             text,
    arrival_delay_s         int,
    departure_delay_s       int,
    predicted_arrival_utc   timestamptz,
    predicted_departure_utc timestamptz
);
CREATE UNLOGGED TABLE IF NOT EXISTS psa.rt_stage_trip (
    snapshot_utc    timestamptz,
    trip_id         text,
    start_date      date,
    trip_status     text,
    n_stop_updates  int
);

-- Raw history of every forecast we saw (kept RAW_RETENTION_DAYS, default 7, by maintenance.py).
-- Useful for "how did the forecast change as the train approached?" analysis.
CREATE TABLE IF NOT EXISTS psa.rt_stop_update (LIKE psa.rt_stage_stop);
CREATE INDEX IF NOT EXISTS rt_stop_update_snapshot ON psa.rt_stop_update (snapshot_utc);
