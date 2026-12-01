"""Hourly job: data-quality checks + clean-up of old raw realtime rows.

    python -m pipeline.maintenance

Exits with code 1 when an 'error' check fails, so the GitHub Actions run turns red
and GitHub sends an e-mail - that is our alerting.
"""
import os
import sys
from datetime import UTC, datetime

from pipeline.db import SQL_DIR, connect, log_run

# default: keep raw data (the 7-day study needs all of it); set RAW_RETENTION_DAYS to prune
RAW_RETENTION_DAYS = int(os.environ.get("RAW_RETENTION_DAYS", "3650"))


def run_checks(conn) -> list[tuple]:
    sql = (SQL_DIR / "50_quality_checks.sql").read_text(encoding="utf-8")
    return conn.execute(sql).fetchall()


def main() -> int:
    started = datetime.now(UTC)
    with connect() as conn:
        results = run_checks(conn)
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO ops.quality_result (check_name, severity, failed_rows, description) "
                "VALUES (%s, %s, %s, %s)", results)

        deleted = conn.execute(
            "DELETE FROM psa.rt_stop_update WHERE snapshot_utc < now() - make_interval(days => %s)",
            (RAW_RETENTION_DAYS,)).rowcount

        failed = [r for r in results if r[2] > 0]
        errors = [r for r in failed if r[1] == "error"]
        for name, severity, n, desc in results:
            mark = "FAIL" if n > 0 else "ok  "
            print(f"[{mark}] {severity:7} {name:30} {n:>8}  {desc}")
        print(f"deleted {deleted:,} raw realtime rows older than {RAW_RETENTION_DAYS} days")

        log_run(conn, "maintenance", started, "error" if errors else "ok",
                failed_checks=[r[0] for r in failed], raw_rows_deleted=deleted)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
