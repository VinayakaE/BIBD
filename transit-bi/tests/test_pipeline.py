"""End-to-end test: tiny timetable + two realtime snapshots -> warehouse -> marts.

Needs an empty PostgreSQL database in TEST_DATABASE_URL (CI starts one; see tests.yml).
All schemas in that database are dropped and recreated.
"""
import io
import os
import zipfile
from datetime import UTC, datetime

import psycopg
import pytest
from google.transit import gtfs_realtime_pb2 as rt

TEST_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL not set")

GTFS = {
    "agency.txt": "agency_id,agency_name,agency_url,agency_timezone\n1,Test Bahn BW,https://x,Europe/Berlin\n"
                  "2,Test Bahn Berlin,https://x,Europe/Berlin\n",
    "routes.txt": "route_id,agency_id,route_short_name,route_long_name,route_type\n"
                  "R1,1,RE 5,,2\nR2,2,RE 1,,2\n",
    "trips.txt": "route_id,service_id,trip_id\nR1,S1,BW1\nR1,S1,BWCAN\nR2,S1,BER1\nR1,S1,XBORDER\n",
    "stops.txt": 'stop_name,parent_station,stop_id,stop_lat,stop_lon,location_type,platform_code\n'
                 'Stuttgart Hbf,,s1,48.7838,9.1819,1,\n'
                 '"Stuttgart Hbf, Gleis 5",s1,s1p,48.7840,9.1820,,5\n'
                 'Esslingen(Neckar),,s2,48.7394,9.3047,,\n'
                 'Plochingen,,s3,48.7120,9.4190,,\n'
                 'Goeppingen,,s4,48.7030,9.6520,,\n'
                 'Neu-Ulm (Bavaria),,x1,48.3950,10.0050,,\n'
                 'Berlin Hbf,,b1,52.5250,13.3690,,\n'
                 'Berlin Ostbahnhof,,b2,52.5100,13.4340,,\n',
    "stop_times.txt": "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
                      "BW1,08:00:00,08:00:00,s1p,0\n"
                      "BW1,08:10:00,08:11:00,s2,1\n"
                      "BW1,08:20:00,08:21:00,s3,2\n"
                      "BW1,25:10:00,25:10:00,s4,3\n"
                      "BWCAN,09:00:00,09:00:00,s1p,0\n"
                      "BWCAN,09:20:00,09:20:00,s3,1\n"
                      "XBORDER,10:00:00,10:00:00,s4,0\n"
                      "XBORDER,10:40:00,10:40:00,x1,1\n"
                      "BER1,08:00:00,08:00:00,b1,0\n"
                      "BER1,08:10:00,08:10:00,b2,1\n",
    "calendar.txt": "monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date,service_id\n"
                    "1,1,1,1,1,0,0,20261102,20261130,S1\n",
    "calendar_dates.txt": "service_id,exception_type,date\nS1,2,20261111\nS1,1,20261107\n",
}


def make_snapshot(path, ts: datetime, trips: list[dict]) -> None:
    feed = rt.FeedMessage()
    feed.header.gtfs_realtime_version = "2.0"
    feed.header.timestamp = int(ts.timestamp())
    for i, t in enumerate(trips):
        ent = feed.entity.add()
        ent.id = f"e{i}"
        ent.trip_update.trip.trip_id = t["trip_id"]
        ent.trip_update.trip.start_date = "20261106"
        ent.trip_update.trip.schedule_relationship = t.get("status", 0)
        for seq, arr, dep, rel in t.get("stops", []):
            su = ent.trip_update.stop_time_update.add()
            su.stop_sequence = seq
            su.schedule_relationship = rel
            if arr is not None:
                su.arrival.delay = arr
            if dep is not None:
                su.departure.delay = dep
    path.write_bytes(feed.SerializeToString())


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    os.environ["DATABASE_URL"] = TEST_URL
    with psycopg.connect(TEST_URL, autocommit=True) as c:
        for schema in ("mart", "dwh", "psa", "ops"):
            c.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")

    from pipeline import collect_realtime, load_timetable, setup_db
    setup_db.main()

    tmp = tmp_path_factory.mktemp("data")
    zip_path = tmp / "gtfs.zip"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, text in GTFS.items():
            zf.writestr(name, text)
    zip_path.write_bytes(buf.getvalue())
    assert load_timetable.main(["--zip", str(zip_path), "--version", "rv_test"]) == 0

    SCHED, SKIP = 0, 1
    snap1 = tmp / "snap1.pb"
    make_snapshot(snap1, datetime(2026, 11, 6, 6, 30, tzinfo=UTC), [
        {"trip_id": "BW1", "stops": [(0, None, 60, SCHED), (1, 120, 120, SCHED),
                                     (2, None, None, SCHED), (3, 180, None, SCHED)]},
        {"trip_id": "BER1", "stops": [(0, None, 300, SCHED)]},
        {"trip_id": "BWCAN", "status": 3},   # 3 = CANCELED, no stop updates
    ])
    snap2 = tmp / "snap2.pb"
    make_snapshot(snap2, datetime(2026, 11, 6, 6, 40, tzinfo=UTC), [
        {"trip_id": "BW1", "stops": [(1, 240, 240, SCHED), (2, None, None, SKIP)]},
    ])
    assert collect_realtime.main(["--file", str(snap1)]) == 0
    assert collect_realtime.main(["--file", str(snap2)]) == 0
    assert collect_realtime.main(["--file", str(snap2)]) == 0   # same snapshot again -> skipped

    with psycopg.connect(TEST_URL) as conn:
        yield conn


def q(conn, sql, *params):
    return conn.execute(sql, params).fetchall()


def test_only_bw_trips_loaded(db):
    # XBORDER leaves Baden-Wuerttemberg (Neu-Ulm is in Bavaria) -> left out completely
    assert {r[0] for r in q(db, "SELECT trip_id FROM dwh.dim_trip")} == {"BW1", "BWCAN"}
    assert q(db, "SELECT count(*) FROM dwh.fact_stop_event WHERE trip_id = 'BER1'") == [(0,)]


def test_parent_station_name(db):
    assert q(db, "SELECT station_name, platform_code FROM dwh.dim_stop WHERE stop_id = 's1p'") == \
        [("Stuttgart Hbf", "5")]


def test_service_days(db):
    # 21 weekdays in Nov 2026 from the 2nd, minus 11 Nov, plus Saturday 7 Nov
    days = [r[0].isoformat() for r in q(db, "SELECT service_date FROM dwh.service_day ORDER BY 1")]
    assert len(days) == 21
    assert "2026-11-11" not in days and "2026-11-07" in days


def test_last_forecast_wins(db):
    rows = dict(((r[0]), r[1:]) for r in q(db, """
        SELECT stop_sequence, arrival_delay_s, departure_delay_s, stop_status, n_snapshots
        FROM dwh.fact_stop_event WHERE trip_id = 'BW1'"""))
    assert rows[0] == (None, 60, "SCHEDULED", 1)       # not in snapshot 2 -> unchanged
    assert rows[1] == (240, 240, "SCHEDULED", 2)       # updated by snapshot 2
    assert rows[2] == (None, None, "SKIPPED", 2)
    assert rows[3] == (180, None, "SCHEDULED", 1)


def test_planned_times_in_utc(db):
    rows = dict((r[0], r[1]) for r in q(db, """
        SELECT stop_sequence, coalesce(planned_arrival_utc, planned_departure_utc)
        FROM dwh.fact_stop_event WHERE trip_id = 'BW1'"""))
    assert rows[0] == datetime(2026, 11, 6, 7, 0, tzinfo=UTC)     # 08:00 Berlin (CET)
    assert rows[3] == datetime(2026, 11, 7, 0, 10, tzinfo=UTC)    # 25:10 = 01:10 next day


def test_mart_fill_forward_and_flags(db):
    rows = dict((r[0], r[1:]) for r in q(db, """
        SELECT stop_sequence, delay_s, is_skipped, is_on_time, line_name
        FROM mart.v_stop_event WHERE trip_id = 'BW1'"""))
    assert rows[1] == (240, False, True, "RE 5")
    assert rows[2] == (240, True, None, "RE 5")    # skipped; delay filled from stop 1
    assert rows[3] == (180, False, True, "RE 5")


def test_cancelled_trip(db):
    assert q(db, "SELECT trip_status FROM dwh.fact_trip_day WHERE trip_id = 'BWCAN'") == [("CANCELED",)]


def test_etl_log_and_marts_query(db):
    statuses = [r[0] for r in q(db, "SELECT status FROM ops.etl_log WHERE job = 'collect_realtime' ORDER BY run_id")]
    assert statuses == ["ok", "ok", "skipped"]
    for view in ("kpi_daily", "route_reliability", "station_reliability", "hourly_profile",
                 "trip_status_daily", "collection_health"):
        q(db, f"SELECT * FROM mart.{view}")


def test_quality_checks(db):
    from pipeline.maintenance import run_checks
    results = {r[0]: r[2] for r in run_checks(db)}
    assert results["trip_without_schedule"] == 0
    assert results["stop_event_without_route"] == 0
