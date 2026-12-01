"""Database helpers shared by all pipeline jobs."""
import json
import os
from collections.abc import Iterable, Sequence
from datetime import datetime
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
USER_AGENT = "transit-bi-student-project"


def _load_dotenv() -> None:
    """Read KEY=value lines from .env (local runs). GitHub Actions passes secrets as env vars instead."""
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def connect() -> psycopg.Connection:
    _load_dotenv()
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL is not set. Copy .env.example to .env and fill it in.")
    return psycopg.connect(url, connect_timeout=30)


def run_sql_file(conn: psycopg.Connection, name: str) -> None:
    """Execute a whole .sql file from the sql/ folder (no parameters, several statements)."""
    conn.execute((SQL_DIR / name).read_text(encoding="utf-8"))


def bulk_insert(conn: psycopg.Connection, table: str, columns: Sequence[str], rows: Iterable[tuple]) -> int:
    """Fast load with COPY. Set BULK_METHOD=insert for databases without COPY support (local PGlite tests)."""
    cols = ", ".join(columns)
    n = 0
    if os.environ.get("BULK_METHOD", "copy") == "insert":
        rows = list(rows)
        placeholders = ", ".join(["%s"] * len(columns))
        with conn.cursor() as cur:
            cur.executemany(f"INSERT INTO {table} ({cols}) VALUES ({placeholders})", rows)
        return len(rows)
    with conn.cursor() as cur, cur.copy(f"COPY {table} ({cols}) FROM STDIN") as copy:
        for row in rows:
            copy.write_row(row)
            n += 1
    return n


def log_run(conn: psycopg.Connection, job: str, started_at: datetime, status: str,
            snapshot_utc: datetime | None = None, **details) -> None:
    conn.execute(
        "INSERT INTO ops.etl_log (job, started_at, status, snapshot_utc, details) VALUES (%s, %s, %s, %s, %s)",
        (job, started_at, status, snapshot_utc, json.dumps(details, default=str)),
    )
