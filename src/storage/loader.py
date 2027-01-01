
"""
FitBridge AI
SQLite Data Loading Engine

Features:
- Idempotent UPSERT operations
- Transaction management
- Record-level error isolation
- Parent-child relational loading
- ETL audit logging
- Extraction completeness tracking
"""

import json
import sqlite3
import uuid

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from src.storage.database import get_connection
from src.transformation.transformers import (
    TRANSFORMERS,
    transform_sleep_stages
)


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"

SOURCES = {
    "steps": ("steps.json", "fact_steps"),
    "heart-rate": (
        "heart-rate.partial.json",
        "fact_heart_rate"
    ),
    "sleep": ("sleep.json", "fact_sleep"),
    "exercise": ("exercise.json", "fact_exercise")
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def upsert_record(
    connection,
    table,
    record,
    primary_key="record_id"
):

    columns = list(record.keys())

    column_names = ", ".join(columns)

    placeholders = ", ".join(
        ["?"] * len(columns)
    )

    update_columns = ", ".join(
        f"{column} = excluded.{column}"
        for column in columns
        if column != primary_key
    )

    sql = f"""
        INSERT INTO {table} ({column_names})
        VALUES ({placeholders})
        ON CONFLICT ({primary_key})
        DO UPDATE SET {update_columns}
    """

    connection.execute(
        sql,
        tuple(record[column] for column in columns)
    )


def load_data_type(
    connection,
    data_type,
    filename,
    table
):

    run_id = str(uuid.uuid4())
    started_at = utc_now()

    with open(
        RAW_DIR / filename,
        encoding="utf-8"
    ) as file:
        payload = json.load(file)

    records = payload.get("dataPoints", [])
    complete = payload.get("extractionComplete")

    loaded = 0
    rejected = 0
    stages_loaded = 0

    errors = Counter()

    transformer = TRANSFORMERS[data_type]

    with connection:

        connection.execute("""
            INSERT INTO etl_run_log (
                run_id,
                data_type,
                started_at,
                records_extracted,
                extraction_complete,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            run_id,
            data_type,
            started_at,
            len(records),
            complete,
            "RUNNING"
        ))

        for record in records:

            connection.execute(
                "SAVEPOINT record_load"
            )

            try:

                transformed = transformer(record)

                upsert_record(
                    connection,
                    table,
                    transformed
                )

                stage_count = 0

                if data_type == "sleep":

                    sleep_id = transformed["record_id"]

                    stages = transform_sleep_stages(
                        record,
                        sleep_id
                    )

                    if "stages" in record["sleep"]:

                        connection.execute("""
                            DELETE FROM fact_sleep_stages
                            WHERE sleep_id = ?
                        """, (sleep_id,))

                    for stage in stages:

                        upsert_record(
                            connection,
                            "fact_sleep_stages",
                            stage,
                            primary_key="stage_id"
                        )

                        stage_count += 1

                connection.execute(
                    "RELEASE SAVEPOINT record_load"
                )

                loaded += 1
                stages_loaded += stage_count

            except (
                ValueError,
                TypeError,
                KeyError,
                OverflowError,
                sqlite3.IntegrityError
            ) as error:

                connection.execute(
                    "ROLLBACK TO SAVEPOINT record_load"
                )

                connection.execute(
                    "RELEASE SAVEPOINT record_load"
                )

                rejected += 1
                errors[type(error).__name__] += 1

        if rejected:
            status = "COMPLETED_WITH_ERRORS"
        elif complete is not True:
            status = "PARTIAL_SOURCE"
        else:
            status = "SUCCESS"

        connection.execute("""
            UPDATE etl_run_log
            SET
                completed_at = ?,
                records_loaded = ?,
                records_rejected = ?,
                status = ?,
                error_message = ?
            WHERE run_id = ?
        """, (
            utc_now(),
            loaded,
            rejected,
            status,
            json.dumps(dict(errors)) if errors else None,
            run_id
        ))

    print(f"\nData type: {data_type}")
    print(f"Source file: {filename}")
    print(f"Input records: {len(records)}")
    print(f"Loaded: {loaded}")
    print(f"Rejected: {rejected}")
    print(f"Status: {status}")

    if data_type == "sleep":
        print(f"Sleep stages loaded: {stages_loaded}")

    if errors:
        print(f"Error types: {dict(errors)}")

    return loaded, rejected, stages_loaded


def run_loader():

    connection = get_connection()

    total_loaded = 0
    total_rejected = 0
    total_stages = 0

    print("\nFitBridge AI - Database Loading")
    print("=" * 50)

    try:

        for data_type, source in SOURCES.items():

            filename, table = source

            loaded, rejected, stages = load_data_type(
                connection,
                data_type,
                filename,
                table
            )

            total_loaded += loaded
            total_rejected += rejected
            total_stages += stages

        print("\nLoading Summary")
        print("=" * 50)
        print(f"Records loaded: {total_loaded}")
        print(f"Records rejected: {total_rejected}")
        print(f"Sleep stages loaded: {total_stages}")
        print(
            f"Total fact rows processed: "
            f"{total_loaded + total_stages}"
        )

    finally:
        connection.close()

    if total_rejected:
        raise SystemExit(1)


if __name__ == "__main__":
    run_loader()
