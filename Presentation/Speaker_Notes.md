# Transit BI – Milestone Presentation: speaker notes

## 1. Transit BI

Welcome. We are presenting the Phase 1 milestone of our BI and Big Data project, Transit BI. We act as a small analytics team for a regional rail operator in Baden-Württemberg. We combine the official timetable with live delay forecasts in a PostgreSQL data warehouse. Today we cover Tasks 1 to 4 from the course roadmap (project definition, business case, dataset and warehouse design) and close with our status, open questions and next steps for Phase 2. [Introduce team members here.]

## 2. Agenda

Our structure follows the milestone roadmap from the course: Introduction (Task 1), Business Case (Task 2), Dataset (Task 3) and Design (Task 4), and we close with the milestone summary, the questions we would like feedback on, and our next steps.

## 3. Introduction

Section 1: the introduction. We explain why we chose this project, what is in and out of scope, who does what, and how we planned the work.

## 4. Why this project: motivation and background

Two motivations. Course: we want to practise the whole BI life cycle the course describes, from acquisition to action, including a proper dimensional warehouse and automated ETL. Domain: train punctuality matters, and Germany publishes open realtime delay forecasts. The catch is that the feed has no archive: it is replaced roughly every 10 seconds. So the value of our system is that it builds the history that does not exist anywhere else. The numbers at the bottom are real: each snapshot holds about 49,000 trips for Germany; between 8 and 11 November we loaded 535 snapshots, which produced 3.88 million raw forecast rows in our staging area (psa.rt_stop_update).

## 5. Scope, objectives and goals

Our business question drives everything: where and when are regional trains in Baden-Württemberg late, and which lines and stations are the least reliable. Four objectives: collect, integrate, measure, and in Phase 2 visualise and analyse. Scope: the regional rail feed, and only trips whose every stop lies inside the exact Baden-Württemberg outline; collection runs every 5 minutes between 05:00 and 22:00 from 8 to 15 November. Cross-border trips, buses and trams, and train-level linking of delays with passenger counts are out of scope. Whether the passenger counts dataset becomes part of the warehouse is still open – we would like your feedback on that.

## 6. Team and roles

[Each team member introduces themselves and their role.] Our team briefing proposed four role areas: data collection and ETL, warehouse and SQL, dashboard, and analytics/ML. Under each role we list the concrete project artefacts it is responsible for. NOTE FOR THE TEAM: names and the final assignment were not found in the project files – fill them in before the presentation.

## 7. Project approach and justification

Our approach is requirements-driven, as in the Haertzen dimensional-modelling material: we start from the business question, derive the KPIs, and from the KPIs the facts and dimensions. One thing is specific to our data: the realtime feed has no history, so we started collecting before the design was finished. The warehouse is layered: a persistent staging area keeps data as delivered, the dwh layer holds the star schema, and the mart layer holds the KPI views. Everything is plain SQL and Python, safe to re-run, and covered by nine end-to-end tests.

## 8. Project planning: phases, timeline and milestones

This is our plan along the six parts of the course roadmap. Parts I and II, the project initialization and the architecture and design work, ran from the task release on 26 October until now. Because the provider keeps no history, we started the realtime collector on 8 November; it runs every five minutes, 05:00 to 22:00, until 15 November. Today's milestone is Part III. A working ETL prototype for Part IV already exists. Dates for Parts V and VI (dashboard, analytics, integration, testing, documentation, final presentation) are not fixed yet and are shown dashed – to be confirmed once the final presentation date is known.

## 9. Business Case

Section 2: the business case. We describe the domain and the business problem, derive the requirements, define our KPIs with the course schema, and state how we measure success.

## 10. Domain and business problem

Our domain is regional passenger rail in Baden-Württemberg; we play the analytics team of an operator, and our users are operations and quality managers. The problem has three parts: the delay data exists only live and is gone after a few seconds; there is therefore no overview of where and when service is unreliable; and integrating realtime with the timetable is not trivial because trips must be matched by trip ID, service day and stop sequence. Our answer is to record the feed, integrate it, and report reliability KPIs – including how complete our own data collection is.

## 11. Requirements analysis

We translated the users' questions into functional requirements, and each requirement maps to a view in our mart layer: kpi_daily for the overall trend, route_reliability for the lines, station_reliability for a map, hourly_profile for peak versus off-peak, trip_status_daily for cancellations, and collection_health plus ops.quality_result for trust in the data. On the right are the non-functional requirements: automation, history, re-runnable loads, free tools, a read-only user for the dashboard, licence attribution, and transparent limitations.

## 12. KPI definitions

These are our six KPIs, exactly as implemented in sql/40_marts.sql. Average delay in minutes; on-time performance, which is the share of stop events with less than five minutes delay; its complement, delayed five minutes or more; the skipped-stop rate, which also counts stops of cancelled trips; cancelled trips per day and line; and collection coverage, which tells us how complete our own data is. Two definitions matter: delay is the last forecast we saw for a stop, filled forward along the trip, and only completed stops count, because forecasts for future stops can still change.

## 13. KPI definition sheet: on-time performance

Here we apply the course's KPI definition schema to our main KPI, on-time performance. Identification, description, addressee, formula, unit and periodicity, dimensions and aggregation behaviour are all defined. Important: it is a ratio, so it must be recomputed from event counts at every aggregation level rather than averaging percentages. The fields in amber – target value, tolerance, escalation and person in charge – are not defined yet; we would like your input on a sensible target. The example values are real but preliminary, computed from the first three and a half days of collected data.

## 14. Success criteria

We measure project success with seven criteria. Collection: the threshold comes from our quality checks – at least 10 of 12 snapshots per hour and no gap above 30 minutes. Coverage was 91 to 100 percent on the first days and dropped on 11 November because of a feed outage. Integration is complete: every one of the 190,844 stop events has its planned time and all dimension keys. All KPIs can be computed. The quality checks are written but have not been run on our local database yet. Nine end-to-end tests exist and the last recorded run had no failures. Business value will be shown with the dashboard in Phase 2.

## 15. Dataset

Section 3: the dataset. We show where the data comes from, how it is structured, what we found when exploring it, and how we prepare it for the warehouse.

## 16. Data acquisition and data source inventory

Our data source inventory. One: the regional-rail GTFS timetable from gtfs.de, provided by DELFI under CC BY-SA 4.0 – about 101,000 trips and 1.47 million stop times for Germany. Two: the GTFS-Realtime feed, a binary protocol buffer that is replaced about every 10 seconds; our sample snapshot had 51,463 entities and 323,096 stop updates. Three: passenger counts from NVBW, 14.65 million rows from December 2024 to June 2025 – downloaded and profiled, but not yet integrated in the warehouse, because the time periods do not overlap and the station IDs differ. Four: the exact Baden-Württemberg outline from OpenStreetMap, which we use to filter trips.

## 17. Data understanding: structure and join keys

To understand the data: the static timetable is relational. Agency has routes, routes have trips, trips have stop times, stop times reference stops, and calendar plus calendar_dates say on which days a service runs. Stops have a parent-station hierarchy. The realtime feed is a nested protocol-buffer message: a header with the snapshot time, trip updates with trip_id and start_date, and stop-time updates with the delays in seconds. The key insight is the join: trip_id plus start_date plus stop_sequence links a forecast to exactly one planned stop on one service day. Updates are sparse, so delays are filled forward, and route_id is often empty in the feed, so we recover it from the timetable.

## 18. Sample data: what the raw sources look like

To make the data tangible, these are real rows. Top: one trip from our sample realtime snapshot after flattening the protocol buffer. You can see the properties we just described: delays in seconds, no arrival delay at the first stop, and missing stop sequences, which is why we fill forward. Middle: the first two rows of the passenger-count file with its German column names – date, day type, network, train number, line, departure time, station, the national stop ID, boardings, alightings and load. Note that the station ID is a DHID, not a GTFS stop_id. Bottom: three lines from our collector log – a normal run, the empty feed on 11 November, and the recovery.

## 19. Data exploration: volumes, scope and collection

Exploration of volumes. The national feed is large, but our scope is Baden-Württemberg: of about 101,000 trips, 11,936 run entirely inside the state; 2,417 of 15,742 stops lie inside the outline; 191,848 planned stops and 140 lines remain. On the right is the evidence that collection works: 48 snapshots on the first evening, then 197 and 204 on the two full days – 204 is the maximum for 05:00 to 22:00 – and 86 on 11 November up to the time of this extract, with an outage in the afternoon. From each snapshot we keep roughly 1,000 BW trips and about 5,500 stop updates. In total: 3.88 million raw forecast rows, condensed into 190,844 stop events and 15,154 trip-days in the facts.

## 20. Initial findings from the collected data

First findings – clearly preliminary, three and a half days of data, and delays are forecasts. Most stop events are within three minutes, but there is a long tail: about 43,000 events are five minutes or more late. Over the whole period the average delay is 3.21 minutes, 76.2 percent of stops are on time and 3.6 percent are skipped. The weekday curve already shows the pattern the business question is about: reliability falls in the morning peak and is worst in the evening peak, around 64 percent at 18:00. Sunday was much better than the weekdays, 90.7 against 73 to 79 percent. Among lines with enough data, RE55 and RB41 have the lowest on-time rate. We will confirm all of this once the full collection window is in.

## 21. Data preparation and data quality findings

Data preparation follows the course pattern: data lands unchanged in the staging area and is cleaned on its way into the star schema. For the timetable we filter to Baden-Württemberg with an exact point-in-polygon test, keep only trips that never leave the state, convert GTFS times – which can exceed 24:00 – into offsets, and expand the calendar with its exceptions into actual service days. For realtime we flatten the protobuf, keep our trips, and upsert so that the newest forecast wins. The mart then fills delays forward and flags completed, on-time and skipped stops. Quality findings so far: 38 events with implausible delays of about minus 24 hours – a day roll-over issue around midnight that our quality rule already flags – about 11 percent of events without an arrival delay, 3.9 percent skipped stops, no cancellations yet, and 16 failed collector runs caused by network errors and an empty feed.

## 22. Design

Section 4: the design. We go from the overall solution architecture to the warehouse layers, the star schema with all keys, the data mart views, the SQL DDL and finally the ETL design.

## 23. BI and analytics solution architecture

The solution architecture, arranged along the course framework of acquisition, marshalling, analysis and action. Acquisition: the timetable ZIP and the realtime feed; the passenger counts are dashed because their integration is still open. Marshalling: Python jobs load the timetable and collect realtime snapshots; on our machine macOS launchd triggers the collector every five minutes between 05:00 and 22:00, and GitHub Actions workflows for a cloud run are prepared in the repository. Everything lands in one PostgreSQL database called transit, currently local, with an Azure deployment described as an option. Analysis happens on the mart views with SQL today; the advanced analytics model and the Power BI dashboard for operations and quality managers follow in Phase 2.

## 24. Data warehouse architecture: layers and tables

Our warehouse is one PostgreSQL database with four schemas, which correspond to the PSA, DWH and data-mart layers from the course, plus an ops schema for monitoring. The psa layer stores the timetable files exactly as delivered, all as text, and the raw realtime forecasts. The dwh layer is the star schema: six dimension tables, two helper tables and two fact tables, in green. The mart layer consists of seven views with the KPI logic. Ops holds the run log and data-quality results. The counts are real, from our local database: for example 3.9 million raw forecasts become 190,844 stop events. Note that the quality-result table is still empty because the maintenance job is not yet scheduled locally.

## 25. Conceptual model: star schema with two facts

The conceptual model. We have two fact tables at different grains: fact_stop_event, one train at one stop on one service day, and fact_trip_day, one train run on one service day, which also captures fully cancelled trips. They share the conformed dimensions dim_date, dim_route and dim_trip; the stop event additionally uses dim_hour and dim_stop. In the course's terminology this is a galaxy or fact constellation. It is a star schema with one snowflaked branch: dim_trip references dim_feed_version, because a trip ID only has meaning within one timetable version. Every relationship is one-to-many from dimension to fact.

## 26. Logical model: fact tables

Here are the two fact tables exactly as defined in our DDL. fact_stop_event has a composite primary key of trip_id, start_date and stop_sequence, five foreign keys to dim_date, dim_hour, dim_stop, dim_route and dim_trip, the planned times in UTC, the arrival and departure delay in seconds, the stop and trip status, and three columns that document how many snapshots contributed. fact_trip_day has trip_id and start_date as key and three foreign keys. Both are event facts that are updated in place: when a newer snapshot arrives, the forecast is overwritten, so the stored value is the last forecast before the train passed. trip_id and start_date behave as a degenerate dimension.

## 27. Logical model: dimension tables

All dimension tables with every column from the DDL. Following the Haertzen recommendations, dimensions use generated surrogate keys – stop_key, route_key, trip_key – while the GTFS IDs are kept as unique business keys. dim_date uses the smart key yyyymmdd, filled for 2025 to 2030 with Baden-Württemberg holidays and a day type; dim_hour has 24 rows with time bands such as morning and evening peak. dim_trip is unique per trip and timetable version and references dim_feed_version. In grey are two helper tables used by the ETL: the planned stops of every trip and the expanded running days. Slowly changing behaviour: route and stop attributes are overwritten, type 1, while trips are versioned by timetable.

## 28. Data mart layer: KPI views for the dashboard

The data mart layer consists of seven views. v_stop_event is the wide, denormalised view: every stop event joined to all dimensions, with the derived delay and the flags on-time, delayed, skipped and completed. The four reliability views aggregate it by day, by line, by station and by day type and hour. trip_status_daily comes from the second fact table and counts cancelled trips, and collection_health is computed from our run log. Because the KPI logic lives only here, the dashboard and any SQL analysis will always show the same numbers.

## 29. SQL DDL: fact tables

The roadmap asks for the SQL DDL of the warehouse schema as a deliverable, so here is an excerpt: the two fact tables as they are defined in sql/20_dwh_tables.sql. You can see the composite primary keys and the REFERENCES clauses that implement the foreign keys to the dimensions. All DDL scripts are safe to re-run, because they use IF NOT EXISTS, and they are executed by one setup job. The complete DDL for all layers is in the sql folder of our project.

## 30. ETL design and data flow

Our ETL design is really ELT: Python extracts and stages the data, SQL inside PostgreSQL does the transformation. There are three flows. The timetable flow runs whenever gtfs.de publishes a new version: download, stage as text, filter to Baden-Württemberg, then one transaction loads the dimensions and helper tables. As the course material stresses, dimensions are always loaded before facts, so the foreign keys can be resolved. The realtime flow runs every five minutes: download, flatten, keep our trips, stage, and upsert the two facts, logging every run. The maintenance flow runs the eight quality rules and the retention clean-up; it is implemented but not yet scheduled on our local machine – that is part of Task 6.

## 31. Milestone

Section 5: the milestone summary. Where we stand against the roadmap, what was difficult, what we would like feedback on, and what comes next.

## 32. Phase 1 summary: status and evidence

Summary against the roadmap. Task 1 is in progress only because the team names and the responsibility matrix still have to be added. Tasks 2, 3 and 4 are done: the business case with KPIs, the source inventory with exploration from our own warehouse, and the star schema DDL, which is not only designed but created and loaded. Task 5 is today; we will record your feedback in a feedback log. We are also ahead of plan on Task 6: the timetable and realtime ETL flows already run, with nine end-to-end tests. Key evidence on the right: ten warehouse tables, seven KPI views, 190,844 loaded stop events, nine tests.

## 33. Challenges and how we handle them

Six challenges we met in Phase 1. The biggest is that the source keeps no history, so collection had to start early and must not stop. Delays are forecasts, which we state openly. The feed itself had outages – a DNS error, a refused connection and an empty feed on 11 November – which our run log and coverage view make visible. We found a day roll-over problem around midnight that produces delays of about minus 24 hours; the quality rule catches it and we will fix it in Task 6. An early bounding-box filter caught neighbouring regions, so we switched to the exact state outline. And the passenger data cannot be joined row by row, which is why its role is still open.

## 34. Feedback questions and next steps

We would value your feedback on five points. First, whether to integrate the passenger counts as a second fact at station, weekday and hour level. Second, whether Power BI is acceptable, since the roadmap mentions open-source BI tools. Third, whether seven days of collection is enough. Fourth, whether the last forecast is an acceptable proxy for the actual delay. And fifth, a realistic target for on-time performance. Our next steps: Task 6 completes the ETL with scheduled quality checks and the midnight fix; Task 7 builds the dashboard on the mart views; Task 8 adds a model; Tasks 9 to 12 integrate, test, document and deliver.

## 35. Thank you – questions?

Thank you. We are happy to take questions, and we will record your feedback in our feedback log for Phase 2. The data sources and their licences are listed here, as the CC BY-SA licence requires attribution.
