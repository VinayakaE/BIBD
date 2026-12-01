-- Star schema. Two facts at different grains share the same dimensions:
--   fact_stop_event : one train at one stop on one service day (last delay forecast we saw)
--   fact_trip_day   : one train run on one service day (status, e.g. cancelled)

------------------------------------------------------------ dimensions
CREATE TABLE IF NOT EXISTS dwh.dim_date (
    date_key          int PRIMARY KEY,          -- yyyymmdd
    full_date         date NOT NULL UNIQUE,
    year              smallint,
    quarter           smallint,
    month             smallint,
    month_name        text,
    day               smallint,
    iso_weekday       smallint,                 -- 1 = Monday ... 7 = Sunday
    weekday_name      text,
    iso_week          smallint,
    is_weekend        boolean,
    is_public_holiday boolean NOT NULL DEFAULT false,   -- Baden-Wuerttemberg holidays
    holiday_name      text,
    day_type          text                      -- Weekday / Saturday / Sunday-holiday
);

INSERT INTO dwh.dim_date (date_key, full_date, year, quarter, month, month_name, day,
                          iso_weekday, weekday_name, iso_week, is_weekend)
SELECT to_char(d, 'YYYYMMDD')::int, d::date,
       extract(year FROM d), extract(quarter FROM d), extract(month FROM d),
       to_char(d, 'FMMonth'), extract(day FROM d),
       extract(isodow FROM d), to_char(d, 'FMDay'), extract(week FROM d),
       extract(isodow FROM d) IN (6, 7)
FROM generate_series(date '2025-01-01', date '2030-12-31', interval '1 day') AS g(d)
ON CONFLICT (date_key) DO NOTHING;

-- Public holidays in Baden-Wuerttemberg 2026-2027 (extend when the project runs longer)
UPDATE dwh.dim_date dd
SET is_public_holiday = true, holiday_name = h.name
FROM (VALUES
    (date '2026-01-01', 'Neujahr'),          (date '2026-01-06', 'Heilige Drei Koenige'),
    (date '2026-04-03', 'Karfreitag'),       (date '2026-04-06', 'Ostermontag'),
    (date '2026-05-01', 'Tag der Arbeit'),   (date '2026-05-14', 'Christi Himmelfahrt'),
    (date '2026-05-25', 'Pfingstmontag'),    (date '2026-06-04', 'Fronleichnam'),
    (date '2026-10-03', 'Tag der Deutschen Einheit'), (date '2026-11-01', 'Allerheiligen'),
    (date '2026-12-25', '1. Weihnachtstag'), (date '2026-12-26', '2. Weihnachtstag'),
    (date '2027-01-01', 'Neujahr'),          (date '2027-01-06', 'Heilige Drei Koenige'),
    (date '2027-03-26', 'Karfreitag'),       (date '2027-03-29', 'Ostermontag'),
    (date '2027-05-01', 'Tag der Arbeit'),   (date '2027-05-06', 'Christi Himmelfahrt'),
    (date '2027-05-17', 'Pfingstmontag'),    (date '2027-05-27', 'Fronleichnam'),
    (date '2027-10-03', 'Tag der Deutschen Einheit'), (date '2027-11-01', 'Allerheiligen'),
    (date '2027-12-25', '1. Weihnachtstag'), (date '2027-12-26', '2. Weihnachtstag')
) AS h(d, name)
WHERE dd.full_date = h.d;

UPDATE dwh.dim_date
SET day_type = CASE WHEN is_public_holiday OR iso_weekday = 7 THEN 'Sunday/holiday'
                    WHEN iso_weekday = 6 THEN 'Saturday'
                    ELSE 'Weekday' END;

CREATE TABLE IF NOT EXISTS dwh.dim_hour (
    hour_key   smallint PRIMARY KEY,   -- 0..23, local time
    hour_label text,
    time_band  text                    -- Morning peak 06-09, Evening peak 16-19, ...
);
INSERT INTO dwh.dim_hour (hour_key, hour_label, time_band)
SELECT h, lpad(h::text, 2, '0') || ':00',
       CASE WHEN h BETWEEN 6 AND 8   THEN 'Morning peak'
            WHEN h BETWEEN 9 AND 15  THEN 'Daytime'
            WHEN h BETWEEN 16 AND 18 THEN 'Evening peak'
            WHEN h BETWEEN 19 AND 22 THEN 'Evening'
            ELSE 'Night' END
FROM generate_series(0, 23) AS h
ON CONFLICT (hour_key) DO NOTHING;

CREATE TABLE IF NOT EXISTS dwh.dim_feed_version (
    feed_version text PRIMARY KEY,     -- e.g. rv_20261031
    loaded_at    timestamptz,
    valid_from   date,
    valid_to     date,
    n_trips      int,                  -- trips touching Baden-Wuerttemberg
    n_stops      int
);

CREATE TABLE IF NOT EXISTS dwh.dim_route (
    route_key         serial PRIMARY KEY,
    route_id          text NOT NULL UNIQUE,
    route_short_name  text,
    route_long_name   text,
    route_type        smallint,
    agency_id         text,
    agency_name       text,
    line_name         text,            -- short name, else long name, else id
    last_feed_version text
);

CREATE TABLE IF NOT EXISTS dwh.dim_stop (
    stop_key          serial PRIMARY KEY,
    stop_id           text NOT NULL UNIQUE,
    stop_name         text,
    stop_lat          double precision,
    stop_lon          double precision,
    location_type     smallint,        -- 1 = station, NULL/0 = platform or stop point
    parent_station    text,
    station_name      text,            -- name of the parent station (or own name)
    platform_code     text,
    in_bw             boolean,         -- inside the exact Baden-Wuerttemberg outline
    last_feed_version text
);

CREATE TABLE IF NOT EXISTS dwh.dim_trip (
    trip_key              serial PRIMARY KEY,
    trip_id               text NOT NULL,
    feed_version          text NOT NULL REFERENCES dwh.dim_feed_version,
    route_id              text,
    service_id            text,
    origin_stop_name      text,
    destination_stop_name text,
    first_departure       text,        -- HH:MM, may be >= 24:00
    n_stops               smallint,
    UNIQUE (trip_id, feed_version)
);
CREATE INDEX IF NOT EXISTS dim_trip_trip_id ON dwh.dim_trip (trip_id);

-- Planned stops of every trip (from stop_times), times as seconds after service-day midnight
CREATE TABLE IF NOT EXISTS dwh.trip_schedule (
    feed_version       text NOT NULL,
    trip_id            text NOT NULL,
    stop_sequence      int  NOT NULL,
    stop_id            text,
    arrival_offset_s   int,
    departure_offset_s int,
    PRIMARY KEY (feed_version, trip_id, stop_sequence)
);

-- calendar + calendar_dates expanded into the actual days each service runs
CREATE TABLE IF NOT EXISTS dwh.service_day (
    feed_version text NOT NULL,
    service_id   text NOT NULL,
    service_date date NOT NULL,
    PRIMARY KEY (feed_version, service_id, service_date)
);

------------------------------------------------------------ facts
CREATE TABLE IF NOT EXISTS dwh.fact_stop_event (
    trip_id               text NOT NULL,
    start_date            date NOT NULL,          -- service day
    stop_sequence         int  NOT NULL,
    date_key              int      REFERENCES dwh.dim_date,
    hour_key              smallint REFERENCES dwh.dim_hour,
    stop_key              int      REFERENCES dwh.dim_stop,
    route_key             int      REFERENCES dwh.dim_route,
    trip_key              int      REFERENCES dwh.dim_trip,
    planned_arrival_utc   timestamptz,
    planned_departure_utc timestamptz,
    arrival_delay_s       int,                    -- last forecast seen (seconds, negative = early)
    departure_delay_s     int,
    stop_status           text,                   -- SCHEDULED / SKIPPED / NO_DATA
    trip_status           text,                   -- SCHEDULED / CANCELED / ADDED ...
    first_snapshot_utc    timestamptz,
    last_snapshot_utc     timestamptz,
    n_snapshots           int,
    PRIMARY KEY (trip_id, start_date, stop_sequence)
);
CREATE INDEX IF NOT EXISTS fact_stop_event_date  ON dwh.fact_stop_event (date_key);
CREATE INDEX IF NOT EXISTS fact_stop_event_stop  ON dwh.fact_stop_event (stop_key);
CREATE INDEX IF NOT EXISTS fact_stop_event_route ON dwh.fact_stop_event (route_key);

CREATE TABLE IF NOT EXISTS dwh.fact_trip_day (
    trip_id            text NOT NULL,
    start_date         date NOT NULL,
    date_key           int REFERENCES dwh.dim_date,
    route_key          int REFERENCES dwh.dim_route,
    trip_key           int REFERENCES dwh.dim_trip,
    trip_status        text,
    n_stop_updates     int,
    first_snapshot_utc timestamptz,
    last_snapshot_utc  timestamptz,
    n_snapshots        int,
    PRIMARY KEY (trip_id, start_date)
);
