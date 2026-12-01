# Transit BI – Public Transport Performance Analytics (Baden-Württemberg)

BI / Big Data semester project. We collect live delay forecasts for regional trains, combine them
with the official timetable in a PostgreSQL data warehouse, and show reliability KPIs on a dashboard.

**Business question:** where and when are regional trains in Baden-Württemberg late, and which lines
and stations are the least reliable?

## Data sources

| Dataset | Type | Source | How we get it |
|---|---|---|---|
| GTFS timetable (regional rail, Germany) | Static, new version weekly | [download.gtfs.de/germany/rv_free/latest.zip](https://download.gtfs.de/germany/rv_free/latest.zip) | `load-timetable` workflow, daily check, loads only new versions |
| GTFS-Realtime (delay forecasts) | Dynamic, replaced every ~10 s, **no history** | [realtime.gtfs.de/realtime-free.pb](https://realtime.gtfs.de/realtime-free.pb) | `collect-realtime` workflow, every 5 minutes |

Both are published by gtfs.de with data from DELFI e.V. under **CC BY-SA 4.0** – credit them in the report and dashboard.

## Architecture

```
 gtfs.de                 GitHub Actions (free, scheduled)                Azure Database for PostgreSQL
 ───────                 ────────────────────────────────                ────────────────────────────────
 timetable .zip ──daily──► load_timetable.py ──┐                         psa   raw data as delivered
 realtime .pb  ──5 min───► collect_realtime.py ─┼──► SQL transforms ───►  dwh   star schema (facts + dims)
                           maintenance.py ──────┘    (sql/30, sql/60)     mart  KPI views
                           (hourly quality checks)                        ops   run log + quality results
                                                                                │
                                         Power BI Desktop / DBeaver  ◄──────────┘
```

* **psa** (persistent staging area): timetable files as text, realtime snapshots, raw forecast history (7 days)
* **dwh**: `fact_stop_event` (one train at one stop on one day, last forecast wins), `fact_trip_day`,
  dimensions `dim_date`, `dim_hour`, `dim_stop`, `dim_route`, `dim_trip`, `dim_feed_version`,
  plus `trip_schedule` and `service_day`
* **mart**: `v_stop_event`, `kpi_daily`, `route_reliability`, `station_reliability`, `hourly_profile`,
  `trip_status_daily`, `collection_health`
* **ops**: `etl_log` (every run), `quality_result` (every check)

How realtime connects to the timetable: `trip_id` + `start_date` + `stop_sequence`
(see `sql/60_realtime_upsert.sql`).

## Repository layout

```
pipeline/                 Python jobs
  setup_db.py             create/update all tables and views (safe to re-run)
  load_timetable.py       GTFS zip -> psa -> dwh
  collect_realtime.py     realtime snapshot -> psa -> dwh
  maintenance.py          quality checks + delete old raw rows
  db.py                   connection and helpers
sql/
  00_schemas.sql … 20_dwh_tables.sql    table definitions
  30_timetable_to_dwh.sql               timetable transform
  40_marts.sql                          KPI views (+ KPI definitions)
  50_quality_checks.sql                 data-quality rules
  60_realtime_upsert.sql                realtime transform
  queries/analysis_examples.sql         example analysis queries for the report
.github/workflows/        schedules (collector, timetable, maintenance), schema setup, tests
tests/                    end-to-end test with a tiny timetable and two snapshots
```

## Setup (one person does this once)

### 1. Azure for Students

1. Go to <https://azure.microsoft.com/free/students> and sign up with your **university e-mail**
   (no credit card; $100 credit for 12 months).
2. In the [Azure portal](https://portal.azure.com) search **"Azure Database for PostgreSQL flexible servers"** → **Create**.
3. Settings:
   * Resource group: new, e.g. `transit-bi`
   * Server name: e.g. `transit-bi-<team>` (becomes `transit-bi-<team>.postgres.database.azure.com`)
   * Region: Germany West Central or West Europe (if a region is blocked for student accounts, pick another allowed one)
   * PostgreSQL version: 16 or newer
   * Workload type: **Development** → compute **Burstable, B1ms**, storage **32 GiB**
     (this size is listed in Azure's free-services offer; check the price shown before you click Create)
   * High availability: **off**; backup: 7 days, locally redundant
   * Authentication: **PostgreSQL authentication only**; admin user e.g. `transitadmin`, a long password
     *without* `@ : / ?` characters (they break the connection URL)
4. Networking: **Public access**. Add the firewall rule `AllowAll` from `0.0.0.0` to `255.255.255.255`.
   GitHub Actions runs on changing IP addresses, so it cannot be limited to one address. The connection is
   still protected by the password and SSL (`sslmode=require`), and the dashboard uses a read-only user.
5. After it is created: server page → **Databases** → **Add** → name `transit`.

Your connection URL:

```
postgresql://transitadmin:PASSWORD@transit-bi-<team>.postgres.database.azure.com:5432/transit?sslmode=require
```

Keep an eye on **Cost Management** in the portal during the first days to confirm nothing is being charged.

### 2. GitHub

1. Create a **public** repository (public repos get unlimited free Actions minutes; a 5-minute schedule
   would use up a private repo's free minutes). Never commit passwords – `.env` is in `.gitignore`.
2. Push this folder to it (`main` branch – scheduled workflows only run on the default branch).
3. Repository **Settings → Secrets and variables → Actions → New repository secret**:
   name `DATABASE_URL`, value = the connection URL above.
4. **Actions** tab → run **"Set up / update database schema"** (creates all tables and views).
5. Run **"Load timetable (weekly)"** (takes a few minutes).
6. The **"Collect realtime (every 5 min)"** workflow now runs on its own. Check after an hour:
   `SELECT * FROM mart.collection_health ORDER BY hour_utc DESC;` – about 12 snapshots per hour is perfect.

GitHub e-mails the repo owner when a workflow fails. The hourly maintenance job fails on purpose
when no snapshot arrived for 30 minutes, so you notice gaps quickly.

Note: GitHub disables scheduled workflows in repos with no commits for 60 days, and scheduled runs
can start a few minutes late (or occasionally be skipped) when GitHub is busy. Gaps are visible in
`mart.collection_health` – report them honestly.

### 3. Read-only user for the team and the dashboard

Run once as the admin user (DBeaver or Azure portal query editor):

```sql
CREATE ROLE dashboard_reader LOGIN PASSWORD 'choose-another-strong-password';
GRANT CONNECT ON DATABASE transit TO dashboard_reader;
GRANT USAGE ON SCHEMA mart, dwh, ops TO dashboard_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA mart, dwh, ops TO dashboard_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA mart, dwh, ops GRANT SELECT ON TABLES TO dashboard_reader;
```

## Writing SQL (DBeaver)

Install [DBeaver Community](https://dbeaver.io/) → New connection → PostgreSQL → host
`transit-bi-<team>.postgres.database.azure.com`, port 5432, database `transit`, user `dashboard_reader`,
SSL tab: mode `require`. Example queries: `sql/queries/analysis_examples.sql`.

## Dashboard (Power BI Desktop)

1. **Get data → PostgreSQL database**. Server: `transit-bi-<team>.postgres.database.azure.com`, database: `transit`, mode: **Import**.
2. Log in with `dashboard_reader` (Database tab).
3. Load the `mart` views: `kpi_daily`, `route_reliability`, `station_reliability`, `hourly_profile`,
   `trip_status_daily`, `collection_health` (and `v_stop_event` for drill-down).
4. Suggested pages:
   * **Overview** – cards: average delay, on-time %, skipped %; line chart of `kpi_daily`
   * **Lines** – bar chart of `route_reliability` (worst on-time %)
   * **Stations** – map of `station_reliability` (lat/lon, colour = average delay)
   * **Time** – heatmap of `hourly_profile` (day type × hour), peak vs off-peak
   * **Data quality** – `collection_health` coverage over time
5. **Refresh** pulls the newest data from Azure.

## KPI definitions

| KPI | Definition |
|---|---|
| Delay | Last forecast seen for a stop: arrival delay, or departure delay at the first stop; missing values are filled forward from the previous stop of the same trip |
| On-time performance | Share of completed, non-skipped stop events with delay < 5 minutes |
| Delayed 5+ min | Share of completed, non-skipped stop events with delay ≥ 5 minutes |
| Skipped-stop rate | Share of stop events marked SKIPPED or belonging to a CANCELED trip |
| Cancelled trips | Trips with status CANCELED per day and line |
| Collection coverage | Snapshots per hour ÷ 12 |

Only **completed** stops (planned time + delay in the past) count, because forecasts for future stops are not final.

## Running locally (developers)

```bash
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env                       # then put the DATABASE_URL in it
python -m pipeline.setup_db
python -m pipeline.load_timetable          # or --zip path/to/gtfs.zip
python -m pipeline.collect_realtime        # or --file path/to/snapshot.pb(.gz)
python -m pipeline.maintenance
```

Tests need an empty PostgreSQL database (all schemas in it are dropped):

```bash
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres pytest
```

They also run automatically on every push (`.github/workflows/tests.yml`).

## Known limitations (put these in the report)

* **Delays are forecasts**, not measurements. The last forecast before the train reached the stop is our best estimate.
* **Only trains that run entirely inside Baden-Württemberg are kept.** A stop counts as BW if its
  coordinates lie inside the exact state outline (`data/bw_boundary.geojson`, OpenStreetMap, ODbL).
  Any trip with even one stop outside BW (e.g. Stuttgart – Würzburg, Freiburg – Basel, Ulm – Neu-Ulm)
  is left out completely, so cross-border lines are not part of the KPIs.
* **History only exists from the day the collector started.** The provider keeps nothing.
* **Timetable versions:** realtime trips are matched to the newest loaded timetable version that contains the trip.
* **Schedule gaps:** GitHub Actions cron runs can be delayed or skipped; see `mart.collection_health`.
* Station names in the feed are sometimes short (e.g. "Hauptbahnhof (tief)" for Stuttgart); use coordinates on maps.
