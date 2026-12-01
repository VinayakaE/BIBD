"""E-mail notifications for the local realtime schedule (scheduler/collect.sh).

    python -m pipeline.notify start     [--detail TEXT]
    python -m pipeline.notify failure   [--detail TEXT]
    python -m pipeline.notify recovered [--detail TEXT]
    python -m pipeline.notify gap       [--detail TEXT]
    python -m pipeline.notify end
    python -m pipeline.notify test

Settings in .env (never commit it):
    SMTP_USER=sender@gmail.com          # Gmail account that sends the mail
    SMTP_PASSWORD=abcdefghijklmnop      # Gmail *app password* (16 letters), not the normal password
    ALERT_TO=a@gmail.com,b@gmail.com    # comma-separated recipients
    SMTP_HOST=smtp.gmail.com            # optional, default smtp.gmail.com
    SMTP_PORT=465                       # optional, default 465 (SSL)
"""
import argparse
import os
import smtplib
import socket
import sys
from datetime import datetime
from email.message import EmailMessage

from pipeline.db import _load_dotenv, connect

SUBJECTS = {
    "start": "Transit BI: realtime collection STARTED",
    "failure": "Transit BI: realtime collection FAILED",
    "recovered": "Transit BI: realtime collection is working again",
    "gap": "Transit BI: snapshots were MISSED",
    "end": "Transit BI: 7-day realtime collection FINISHED",
    "test": "Transit BI: test e-mail",
}


def db_summary() -> str:
    """Short status of the collected data; never raises (the DB may be the problem)."""
    try:
        with connect() as conn:
            snaps, first, last = conn.execute(
                "SELECT count(DISTINCT snapshot_utc), min(snapshot_utc), max(snapshot_utc) "
                "FROM psa.rt_stop_update").fetchone()
            raw = conn.execute("SELECT count(*) FROM psa.rt_stop_update").fetchone()[0]
            events = conn.execute("SELECT count(*) FROM dwh.fact_stop_event").fetchone()[0]
            trip_days = conn.execute("SELECT count(*) FROM dwh.fact_trip_day").fetchone()[0]
            size = conn.execute("SELECT pg_size_pretty(pg_database_size(current_database()))").fetchone()[0]
        fmt = lambda t: t.astimezone().strftime("%a %d %b %H:%M") if t else "-"
        return (f"Snapshots stored:        {snaps:,}  (expected 12 per hour)\n"
                f"First / last snapshot:   {fmt(first)}  /  {fmt(last)}\n"
                f"psa.rt_stop_update:      {raw:,} rows\n"
                f"dwh.fact_stop_event:     {events:,} rows\n"
                f"dwh.fact_trip_day:       {trip_days:,} rows\n"
                f"Database size:           {size}")
    except Exception as exc:  # noqa: BLE001
        return f"(could not read the database: {exc!r})"


def send(kind: str, detail: str = "") -> None:
    _load_dotenv()
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASSWORD")
    to = [a.strip() for a in os.environ.get("ALERT_TO", "").split(",") if a.strip()]
    if not (user and password and to):
        raise SystemExit("notify: SMTP_USER, SMTP_PASSWORD and ALERT_TO must be set in .env - mail not sent")

    now = datetime.now().astimezone().strftime("%a %d %b %Y %H:%M %Z")
    body = [f"{SUBJECTS[kind]}\nTime: {now}\nComputer: {socket.gethostname()}\n"]
    if detail:
        body.append(f"Details:\n{detail.strip()}\n")
    body.append(f"Data so far (Baden-Wuerttemberg only, database 'transit'):\n{db_summary()}\n")
    body.append("Schedule: every 5 min, 8 Nov 18:00 - 15 Nov 18:00. Log: ~/transit-realtime/logs/collect.log")

    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = SUBJECTS[kind], user, ", ".join(to)
    msg.set_content("\n".join(body))
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(host, port, timeout=30) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)
    print(f"notify: '{kind}' mail sent to {', '.join(to)}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=SUBJECTS)
    ap.add_argument("--detail", default="")
    args = ap.parse_args(argv)
    send(args.kind, args.detail)
    return 0


if __name__ == "__main__":
    sys.exit(main())
