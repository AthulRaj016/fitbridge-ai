
"""
FitBridge AI
Historical Data Coverage Analyzer

Analyzes:
- Earliest and latest measurements
- Available calendar dates
- Daily record distribution
- Missing date coverage
- Extraction completeness
"""

from datetime import date, timedelta

from src.storage.database import get_connection


DATASETS = {
    "steps": (
        "fact_steps",
        "start_time",
        "local_date"
    ),
    "heart-rate": (
        "fact_heart_rate",
        "sample_time",
        "local_date"
    ),
    "sleep": (
        "fact_sleep",
        "end_time",
        "sleep_date"
    ),
    "exercise": (
        "fact_exercise",
        "start_time",
        "exercise_date"
    )
}


def analyze_coverage():

    connection = get_connection()

    print("\nFitBridge AI - Historical Data Coverage")
    print("=" * 60)

    try:

        for data_type, dataset in DATASETS.items():

            table, time_column, date_column = dataset

            result = connection.execute(f"""
                SELECT
                    COUNT(*) AS total_records,
                    MIN({time_column}) AS earliest_record,
                    MAX({time_column}) AS latest_record,
                    MIN({date_column}) AS first_date,
                    MAX({date_column}) AS last_date,
                    COUNT(DISTINCT {date_column})
                        AS available_days,
                    SUM(
                        CASE
                            WHEN {date_column} IS NULL
                            THEN 1 ELSE 0
                        END
                    ) AS missing_date_records
                FROM {table}
            """).fetchone()

            print(f"\nData type: {data_type}")
            print("-" * 60)

            print(
                f"Total records: "
                f"{result['total_records']:,}"
            )

            print(
                f"Earliest record: "
                f"{result['earliest_record']}"
            )

            print(
                f"Latest record: "
                f"{result['latest_record']}"
            )

            print(
                f"Available days: "
                f"{result['available_days']}"
            )

            print(
                f"Records without local date: "
                f"{result['missing_date_records'] or 0}"
            )

            if result["first_date"] and result["last_date"]:

                first = date.fromisoformat(
                    result["first_date"]
                )

                last = date.fromisoformat(
                    result["last_date"]
                )

                calendar_days = (last - first).days + 1

                missing_days = (
                    calendar_days
                    - result["available_days"]
                )

                print(f"Calendar span: {calendar_days} days")
                print(f"Days without records: {missing_days}")

            daily_records = connection.execute(f"""
                SELECT
                    {date_column} AS record_date,
                    COUNT(*) AS record_count
                FROM {table}
                WHERE {date_column} IS NOT NULL
                GROUP BY {date_column}
                ORDER BY {date_column} DESC
                LIMIT 14
            """).fetchall()

            print("\nDaily record distribution:")

            for row in daily_records:

                print(
                    f"  {row['record_date']} | "
                    f"{row['record_count']:,} records"
                )

            latest_run = connection.execute("""
                SELECT
                    extraction_complete,
                    status,
                    completed_at
                FROM etl_run_log
                WHERE data_type = ?
                ORDER BY completed_at DESC
                LIMIT 1
            """, (data_type,)).fetchone()

            if latest_run:

                print(
                    f"\nExtraction complete: "
                    f"{bool(latest_run['extraction_complete'])}"
                )

                print(
                    f"ETL status: "
                    f"{latest_run['status']}"
                )

    finally:

        connection.close()


if __name__ == "__main__":
    analyze_coverage()
