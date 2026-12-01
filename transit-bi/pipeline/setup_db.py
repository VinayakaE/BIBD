"""Create (or update) all schemas, tables and views. Safe to run again at any time.

    python -m pipeline.setup_db
"""
from pipeline.db import connect, run_sql_file

SETUP_FILES = ["00_schemas.sql", "10_psa_tables.sql", "20_dwh_tables.sql", "40_marts.sql"]


def main() -> None:
    with connect() as conn:
        for name in SETUP_FILES:
            print(f"running {name}")
            run_sql_file(conn, name)
    print("database is set up")


if __name__ == "__main__":
    main()
