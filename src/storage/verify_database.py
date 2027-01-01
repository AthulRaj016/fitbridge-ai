
"""
FitBridge AI
Database Verification Utility
"""

from src.storage.database import get_connection


TABLES = [
    "fact_steps",
    "fact_heart_rate",
    "fact_sleep",
    "fact_sleep_stages",
    "fact_exercise",
    "etl_run_log",
    "sync_watermark"
]


def verify_database():

    connection = get_connection()

    print("\nFitBridge AI - Database Verification")
    print("=" * 50)

    try:

        for table in TABLES:

            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table:<25} {count:>10,}")

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        print("\nData Quality Checks")
        print("=" * 50)
        print(f"Database integrity: {integrity}")
        print(f"Foreign key violations: {len(violations)}")

        print("\nETL Execution History")
        print("=" * 50)

        runs = connection.execute("""
            SELECT
                data_type,
                records_loaded,
                records_rejected,
                status
            FROM etl_run_log
            ORDER BY started_at DESC
            LIMIT 8
        """).fetchall()

        for run in runs:
            print(dict(run))

    finally:
        connection.close()


if __name__ == "__main__":
    verify_database()
