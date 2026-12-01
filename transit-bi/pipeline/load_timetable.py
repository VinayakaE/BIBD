"""Weekly job: download the static GTFS timetable and load it into psa -> dwh.

    python -m pipeline.load_timetable                      # download latest.zip from gtfs.de
    python -m pipeline.load_timetable --zip FILE.zip       # use a local zip instead
    python -m pipeline.load_timetable --force              # reload even if this version exists

The version name comes from the file's Last-Modified date, e.g. rv_20261031.
"""
import argparse
import csv
import io
import sys
import tempfile
import urllib.request
import zipfile
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

from pipeline.bw_area import in_bw
from pipeline.db import USER_AGENT, bulk_insert, connect, log_run, run_sql_file

URL = "https://download.gtfs.de/germany/rv_free/latest.zip"

# GTFS file -> (PSA table, columns we keep). Columns missing from a file are loaded as NULL.
FILES = {
    "agency.txt":         ("psa.gtfs_agency", ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"]),
    "routes.txt":         ("psa.gtfs_routes", ["route_id", "agency_id", "route_short_name", "route_long_name",
                                               "route_type", "route_color", "route_text_color"]),
    "trips.txt":          ("psa.gtfs_trips", ["trip_id", "route_id", "service_id", "trip_headsign", "direction_id"]),
    "stop_times.txt":     ("psa.gtfs_stop_times", ["trip_id", "stop_sequence", "stop_id", "arrival_time",
                                                   "departure_time", "pickup_type", "drop_off_type"]),
    "stops.txt":          ("psa.gtfs_stops", ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type",
                                              "parent_station", "platform_code"]),
    "calendar.txt":       ("psa.gtfs_calendar", ["service_id", "monday", "tuesday", "wednesday", "thursday",
                                                 "friday", "saturday", "sunday", "start_date", "end_date"]),
    "calendar_dates.txt": ("psa.gtfs_calendar_dates", ["service_id", "date", "exception_type"]),
}


def download(dest: Path) -> datetime:
    req = urllib.request.Request(URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as resp, open(dest, "wb") as out:
        last_modified = resp.headers.get("Last-Modified")
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    return parsedate_to_datetime(last_modified) if last_modified else datetime.now(UTC)


def read_rows(zf: zipfile.ZipFile, name: str, columns: list[str], feed_version: str):
    with zf.open(name) as raw:
        reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
        for row in reader:
            yield (feed_version, *[(row.get(c) or None) for c in columns])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", type=Path, help="local GTFS zip instead of downloading")
    ap.add_argument("--version", help="feed version name (default: rv_<Last-Modified date>)")
    ap.add_argument("--force", action="store_true", help="load even if the version is already loaded")
    args = ap.parse_args(argv)

    started = datetime.now(UTC)
    with tempfile.TemporaryDirectory() as tmp, connect() as conn:
        if args.zip:
            zip_path = args.zip
            modified = datetime.fromtimestamp(zip_path.stat().st_mtime, UTC)
        else:
            zip_path = Path(tmp) / "latest.zip"
            modified = download(zip_path)
        feed_version = args.version or f"rv_{modified:%Y%m%d}"

        exists = conn.execute("SELECT 1 FROM dwh.dim_feed_version WHERE feed_version = %s",
                              (feed_version,)).fetchone()
        if exists and not args.force:
            print(f"{feed_version} is already loaded - nothing to do (use --force to reload)")
            log_run(conn, "load_timetable", started, "skipped", feed_version=feed_version)
            return 0

        counts = {}
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
            for fname, (table, columns) in FILES.items():
                conn.execute(f"TRUNCATE {table}")
                if fname not in names:
                    print(f"  {fname}: not in feed, skipped")
                    continue
                counts[fname] = bulk_insert(conn, table, ["feed_version", *columns],
                                            read_rows(zf, fname, columns, feed_version))
                print(f"  {fname}: {counts[fname]:,} rows -> {table}")

        # exact state outline: mark which stops lie inside Baden-Wuerttemberg
        conn.execute("TRUNCATE psa.bw_stop")
        stops = conn.execute("SELECT stop_id, stop_lat, stop_lon FROM psa.gtfs_stops").fetchall()
        bw_rows = [(feed_version, sid) for sid, lat, lon in stops
                   if lat and lon and in_bw(float(lat), float(lon))]
        bulk_insert(conn, "psa.bw_stop", ["feed_version", "stop_id"], bw_rows)
        print(f"  {len(bw_rows):,} of {len(stops):,} stops inside Baden-Wuerttemberg")

        print("transforming psa -> dwh")
        run_sql_file(conn, "30_timetable_to_dwh.sql")
        n_trips, valid_from, valid_to = conn.execute(
            "SELECT n_trips, valid_from, valid_to FROM dwh.dim_feed_version WHERE feed_version = %s",
            (feed_version,)).fetchone()
        log_run(conn, "load_timetable", started, "ok", feed_version=feed_version, rows=counts,
                bw_trips=n_trips, valid_from=valid_from, valid_to=valid_to)
        print(f"loaded {feed_version}: {n_trips:,} trips running only inside BW, valid {valid_from} to {valid_to}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
