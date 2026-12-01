#!/bin/bash
# Every 5 min (launchd: at :00, :05, ... :55) from START (8 Nov 18:02) until END (15 Nov 18:00),
# but only between 05:00 and 22:00 each day (last run 21:55). Nothing is collected at night.
# Downloads the GTFS-Realtime feed into memory, keeps only trains running entirely inside
# Baden-Wuerttemberg, and stores them in the local Postgres "transit" database. No files are saved.
# E-mails (pipeline/notify.py): start, first failure, recovered, missed snapshots, end.
START_EPOCH=1794157342
END_EPOCH=1794762000
DIR="$HOME/transit-realtime"
STATE="$DIR/state"
LOG="/Users/abhishekanand1107/Desktop/BIBD#/DATA#/logs/collect.log"
LABEL="com.transitbi.realtime"
PROJECT="/Users/abhishekanand1107/Desktop/BIBD#/transit-bi"
mkdir -p "$STATE"
NOW=$(date +%s)
EMAIL_ENABLED=0   # set to 1 once a Gmail app password is in .env
notify() { [ "$EMAIL_ENABLED" = 1 ] || return 0; (cd "$PROJECT" && .venv/bin/python -m pipeline.notify "$@") >> "$LOG" 2>&1; }

[ "$NOW" -lt "$START_EPOCH" ] && exit 0   # not started yet
HOUR=$((10#$(date +%H)))
if [ "$HOUR" -lt 5 ] || [ "$HOUR" -ge 22 ]; then   # night pause 22:00-05:00
  rm -f "$STATE/last_ok"                            # so the night is not reported as missed snapshots
  exit 0
fi
if [ "$NOW" -ge "$END_EPOCH" ]; then
  echo "$(date -u +%FT%TZ) 7 days reached - stopping schedule" >> "$LOG"
  notify end
  launchctl bootout "gui/$(id -u)/$LABEL"
  exit 0
fi

TS=$(date -u +%Y%m%dT%H%M%SZ)
OUT=$(cd "$PROJECT" && .venv/bin/python -m pipeline.collect_realtime 2>&1)
RC=$?
echo "$OUT" | tail -3 >> "$LOG"

if [ $RC -eq 0 ]; then
  # missed snapshots (Mac asleep/off, schedule not run): more than 15 min since the last good run
  if [ -f "$STATE/last_ok" ]; then
    LAST=$(cat "$STATE/last_ok")
    if [ $((NOW - LAST)) -gt 900 ]; then
      notify gap --detail "No snapshots between $(date -r "$LAST" '+%a %d %b %H:%M') and $(date -r "$NOW" '+%a %d %b %H:%M') (about $(( (NOW - LAST) / 300 - 1 )) missed). Was the Mac asleep or shut down?"
    fi
  fi
  echo "$NOW" > "$STATE/last_ok"
  if [ ! -f "$STATE/started" ]; then
    notify start --detail "$(echo "$OUT" | tail -1)" && touch "$STATE/started"   # retried next run if mail failed
  fi
  if [ -f "$STATE/failing" ]; then
    rm -f "$STATE/failing"
    notify recovered --detail "$(echo "$OUT" | tail -1)"
  fi
else
  echo "$TS FAILED (exit $RC)" >> "$LOG"
  if [ ! -f "$STATE/failing" ]; then   # mail only on the first failure, not every 5 minutes
    touch "$STATE/failing"
    notify failure --detail "$(echo "$OUT" | tail -15)"
  fi
fi
