
"""
FitBridge AI
SQLite Database Initialization

Silver Layer:
- Structured health data storage
- Primary key constraints
- Data quality constraints
- Query optimization indexes
- ETL execution tracking
"""

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_DIR = BASE_DIR / "data" / "warehouse"
DB_PATH = DB_DIR / "fitbridge.db"


def get_connection():

    DB_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")

    return connection


def initialize_database():

    connection = get_connection()

    try:

        connection.executescript("""

        CREATE TABLE IF NOT EXISTS fact_steps (

            record_id TEXT PRIMARY KEY,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            local_date TEXT,
            utc_offset TEXT,
            step_count INTEGER NOT NULL
                CHECK (step_count >= 0),
            device_name TEXT,
            platform TEXT,
            recording_method TEXT,
            ingested_at TEXT DEFAULT CURRENT_TIMESTAMP

        );


        CREATE TABLE IF NOT EXISTS fact_heart_rate (

            record_id TEXT PRIMARY KEY,
            sample_time TEXT NOT NULL,
            local_date TEXT,
            utc_offset TEXT,
            beats_per_minute INTEGER NOT NULL
                CHECK (beats_per_minute > 0),
            device_name TEXT,
            platform TEXT,
            recording_method TEXT,
            ingested_at TEXT DEFAULT CURRENT_TIMESTAMP

        );


        CREATE TABLE IF NOT EXISTS fact_sleep (

            record_id TEXT PRIMARY KEY,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            start_utc_offset TEXT,
            end_utc_offset TEXT,
            sleep_date TEXT,
            sleep_type TEXT,
            minutes_asleep INTEGER,
            minutes_awake INTEGER,
            minutes_in_sleep_period INTEGER,
            minutes_to_fall_asleep INTEGER,
            minutes_after_wake_up INTEGER,
            main_sleep INTEGER,
            device_name TEXT,
            platform TEXT,
            recording_method TEXT,
            source_updated_at TEXT,
            ingested_at TEXT DEFAULT CURRENT_TIMESTAMP

        );


        CREATE TABLE IF NOT EXISTS fact_sleep_stages (

            stage_id TEXT PRIMARY KEY,
            sleep_id TEXT NOT NULL,
            stage_type TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            duration_seconds REAL
                CHECK (duration_seconds >= 0),

            FOREIGN KEY (sleep_id)
                REFERENCES fact_sleep(record_id)
                ON DELETE CASCADE

        );


        CREATE TABLE IF NOT EXISTS fact_exercise (

            record_id TEXT PRIMARY KEY,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            start_utc_offset TEXT,
            end_utc_offset TEXT,
            exercise_date TEXT,
            exercise_type TEXT,
            display_name TEXT,
            calories_kcal REAL,
            distance_mm INTEGER,
            steps INTEGER,
            average_pace_seconds_per_meter REAL,
            average_heart_rate INTEGER,
            active_duration_seconds REAL,
            light_seconds REAL,
            moderate_seconds REAL,
            vigorous_seconds REAL,
            peak_seconds REAL,
            device_name TEXT,
            platform TEXT,
            recording_method TEXT,
            source_updated_at TEXT,
            ingested_at TEXT DEFAULT CURRENT_TIMESTAMP

        );


        CREATE TABLE IF NOT EXISTS etl_run_log (

            run_id TEXT PRIMARY KEY,
            data_type TEXT NOT NULL,
            started_at TEXT NOT NULL,
            completed_at TEXT,
            records_extracted INTEGER DEFAULT 0,
            records_loaded INTEGER DEFAULT 0,
            records_rejected INTEGER DEFAULT 0,
            extraction_complete INTEGER,
            status TEXT NOT NULL,
            error_message TEXT

        );


        CREATE TABLE IF NOT EXISTS sync_watermark (

            data_type TEXT PRIMARY KEY,
            last_synced_at TEXT,
            last_record_time TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP

        );


        CREATE INDEX IF NOT EXISTS idx_steps_date
            ON fact_steps(local_date);

        CREATE INDEX IF NOT EXISTS idx_heart_rate_date
            ON fact_heart_rate(local_date);

        CREATE INDEX IF NOT EXISTS idx_heart_rate_time
            ON fact_heart_rate(sample_time);

        CREATE INDEX IF NOT EXISTS idx_sleep_date
            ON fact_sleep(sleep_date);

        CREATE INDEX IF NOT EXISTS idx_exercise_date
            ON fact_exercise(exercise_date);

        CREATE INDEX IF NOT EXISTS idx_sleep_stages_session
            ON fact_sleep_stages(sleep_id);

        """)

        connection.commit()

        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()

        print("\nFitBridge AI - Database Initialization")
        print("=" * 50)

        print(f"Database: {DB_PATH}")
        print(f"Tables created: {len(tables)}")

        for table in tables:
            print(f"  [OK] {table['name']}")

        print("\nDatabase initialized successfully.")

    finally:

        connection.close()


if __name__ == "__main__":
    initialize_database()
