-- Transform: psa.gtfs_* (one timetable version, all text) -> dwh dimensions.
-- Run by pipeline/load_timetable.py inside one transaction, right after the PSA load.
--
-- Scope: trips whose EVERY stop lies inside Baden-Wuerttemberg. Trips that cross the state
-- border (e.g. Stuttgart - Wuerzburg, Freiburg - Basel) are left out completely.
-- Which stops are inside comes from psa.bw_stop (exact state outline, see pipeline/bw_area.py).

DROP TABLE IF EXISTS tmp_bw_stop, tmp_bw_trip, tmp_used_stop, tmp_sched;

CREATE TEMP TABLE tmp_bw_stop AS
SELECT DISTINCT stop_id
FROM psa.bw_stop;

CREATE TEMP TABLE tmp_bw_trip AS
SELECT st.trip_id
FROM psa.gtfs_stop_times st
LEFT JOIN tmp_bw_stop b USING (stop_id)
GROUP BY st.trip_id
HAVING bool_and(b.stop_id IS NOT NULL);

-- planned stops with times converted to seconds after service-day midnight (handles 25:10:00)
CREATE TEMP TABLE tmp_sched AS
SELECT st.feed_version,
       st.trip_id,
       st.stop_sequence::int AS stop_sequence,
       st.stop_id,
       CASE WHEN st.arrival_time ~ '^\d+:\d\d:\d\d$'
            THEN split_part(st.arrival_time, ':', 1)::int * 3600
               + split_part(st.arrival_time, ':', 2)::int * 60
               + split_part(st.arrival_time, ':', 3)::int END AS arrival_offset_s,
       CASE WHEN st.departure_time ~ '^\d+:\d\d:\d\d$'
            THEN split_part(st.departure_time, ':', 1)::int * 3600
               + split_part(st.departure_time, ':', 2)::int * 60
               + split_part(st.departure_time, ':', 3)::int END AS departure_offset_s
FROM psa.gtfs_stop_times st
JOIN tmp_bw_trip USING (trip_id);

------------------------------------------------------------ feed version
INSERT INTO dwh.dim_feed_version (feed_version, loaded_at, valid_from, valid_to, n_trips, n_stops)
SELECT (SELECT max(feed_version) FROM psa.gtfs_trips),
       now(),
       least((SELECT min(to_date(start_date, 'YYYYMMDD')) FROM psa.gtfs_calendar),
             (SELECT min(to_date(date, 'YYYYMMDD')) FROM psa.gtfs_calendar_dates)),
       greatest((SELECT max(to_date(end_date, 'YYYYMMDD')) FROM psa.gtfs_calendar),
                (SELECT max(to_date(date, 'YYYYMMDD')) FROM psa.gtfs_calendar_dates)),
       (SELECT count(*) FROM tmp_bw_trip),
       (SELECT count(*) FROM tmp_bw_stop)
ON CONFLICT (feed_version) DO UPDATE
SET loaded_at = EXCLUDED.loaded_at, valid_from = EXCLUDED.valid_from, valid_to = EXCLUDED.valid_to,
    n_trips = EXCLUDED.n_trips, n_stops = EXCLUDED.n_stops;

------------------------------------------------------------ routes (newest version wins)
INSERT INTO dwh.dim_route (route_id, route_short_name, route_long_name, route_type,
                           agency_id, agency_name, line_name, last_feed_version)
SELECT DISTINCT ON (r.route_id)
       r.route_id,
       nullif(r.route_short_name, ''),
       nullif(r.route_long_name, ''),
       nullif(r.route_type, '')::smallint,
       r.agency_id,
       a.agency_name,
       coalesce(nullif(r.route_short_name, ''), nullif(r.route_long_name, ''), r.route_id),
       r.feed_version
FROM psa.gtfs_routes r
JOIN psa.gtfs_trips t ON t.route_id = r.route_id
JOIN tmp_bw_trip bt ON bt.trip_id = t.trip_id
LEFT JOIN psa.gtfs_agency a ON a.agency_id = r.agency_id
ORDER BY r.route_id
ON CONFLICT (route_id) DO UPDATE
SET route_short_name = EXCLUDED.route_short_name, route_long_name = EXCLUDED.route_long_name,
    route_type = EXCLUDED.route_type, agency_id = EXCLUDED.agency_id,
    agency_name = EXCLUDED.agency_name, line_name = EXCLUDED.line_name,
    last_feed_version = EXCLUDED.last_feed_version;

------------------------------------------------------------ stops used by those trips + their parent stations
CREATE TEMP TABLE tmp_used_stop AS
SELECT DISTINCT stop_id FROM tmp_sched;

INSERT INTO tmp_used_stop
SELECT DISTINCT s.parent_station
FROM psa.gtfs_stops s
JOIN tmp_used_stop u ON u.stop_id = s.stop_id
WHERE coalesce(s.parent_station, '') <> '';

INSERT INTO dwh.dim_stop (stop_id, stop_name, stop_lat, stop_lon, location_type, parent_station,
                          station_name, platform_code, in_bw, last_feed_version)
SELECT DISTINCT ON (s.stop_id)
       s.stop_id,
       s.stop_name,
       s.stop_lat::float8,
       s.stop_lon::float8,
       nullif(s.location_type, '')::smallint,
       nullif(s.parent_station, ''),
       coalesce(p.stop_name, s.stop_name),
       nullif(s.platform_code, ''),
       EXISTS (SELECT 1 FROM tmp_bw_stop b WHERE b.stop_id = s.stop_id),
       s.feed_version
FROM psa.gtfs_stops s
JOIN (SELECT DISTINCT stop_id FROM tmp_used_stop) u ON u.stop_id = s.stop_id
LEFT JOIN psa.gtfs_stops p ON p.stop_id = nullif(s.parent_station, '')
ORDER BY s.stop_id
ON CONFLICT (stop_id) DO UPDATE
SET stop_name = EXCLUDED.stop_name, stop_lat = EXCLUDED.stop_lat, stop_lon = EXCLUDED.stop_lon,
    location_type = EXCLUDED.location_type, parent_station = EXCLUDED.parent_station,
    station_name = EXCLUDED.station_name, platform_code = EXCLUDED.platform_code,
    in_bw = EXCLUDED.in_bw, last_feed_version = EXCLUDED.last_feed_version;

------------------------------------------------------------ trips (one row per trip per timetable version)
INSERT INTO dwh.dim_trip (trip_id, feed_version, route_id, service_id, origin_stop_name,
                          destination_stop_name, first_departure, n_stops)
SELECT t.trip_id, t.feed_version, t.route_id, t.service_id,
       so.stop_name, sd.stop_name,
       lpad((f.first_dep_s / 3600)::text, 2, '0') || ':' || lpad(((f.first_dep_s % 3600) / 60)::text, 2, '0'),
       f.n_stops
FROM psa.gtfs_trips t
JOIN (SELECT trip_id,
             count(*) AS n_stops,
             (array_agg(stop_id ORDER BY stop_sequence))[1]      AS first_stop,
             (array_agg(stop_id ORDER BY stop_sequence DESC))[1] AS last_stop,
             (array_agg(coalesce(departure_offset_s, arrival_offset_s) ORDER BY stop_sequence))[1] AS first_dep_s
      FROM tmp_sched
      GROUP BY trip_id) f ON f.trip_id = t.trip_id
LEFT JOIN psa.gtfs_stops so ON so.stop_id = f.first_stop
LEFT JOIN psa.gtfs_stops sd ON sd.stop_id = f.last_stop
ON CONFLICT (trip_id, feed_version) DO NOTHING;

INSERT INTO dwh.trip_schedule (feed_version, trip_id, stop_sequence, stop_id, arrival_offset_s, departure_offset_s)
SELECT feed_version, trip_id, stop_sequence, stop_id, arrival_offset_s, departure_offset_s
FROM tmp_sched
ON CONFLICT DO NOTHING;

------------------------------------------------------------ running days of each service
-- 1) weekly pattern from calendar
INSERT INTO dwh.service_day (feed_version, service_id, service_date)
SELECT c.feed_version, c.service_id, d::date
FROM psa.gtfs_calendar c
JOIN (SELECT DISTINCT t.service_id FROM psa.gtfs_trips t JOIN tmp_bw_trip b ON b.trip_id = t.trip_id) s
  ON s.service_id = c.service_id
CROSS JOIN LATERAL generate_series(to_date(c.start_date, 'YYYYMMDD'),
                                   to_date(c.end_date, 'YYYYMMDD'), interval '1 day') AS g(d)
WHERE (ARRAY[c.monday, c.tuesday, c.wednesday, c.thursday, c.friday, c.saturday, c.sunday])
      [extract(isodow FROM d)::int] = '1'
ON CONFLICT DO NOTHING;

-- 2) exception_type 1 = extra running day
INSERT INTO dwh.service_day (feed_version, service_id, service_date)
SELECT cd.feed_version, cd.service_id, to_date(cd.date, 'YYYYMMDD')
FROM psa.gtfs_calendar_dates cd
JOIN (SELECT DISTINCT t.service_id FROM psa.gtfs_trips t JOIN tmp_bw_trip b ON b.trip_id = t.trip_id) s
  ON s.service_id = cd.service_id
WHERE cd.exception_type = '1'
ON CONFLICT DO NOTHING;

-- 3) exception_type 2 = service removed that day
DELETE FROM dwh.service_day sd
USING psa.gtfs_calendar_dates cd
WHERE sd.feed_version = cd.feed_version
  AND sd.service_id = cd.service_id
  AND sd.service_date = to_date(cd.date, 'YYYYMMDD')
  AND cd.exception_type = '2';

DROP TABLE IF EXISTS tmp_bw_stop, tmp_bw_trip, tmp_used_stop, tmp_sched;
