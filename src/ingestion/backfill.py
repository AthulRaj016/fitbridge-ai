
"""
FitBridge AI
Historical Heart Rate Backfill Engine

Features:
- Six-hour extraction windows
- Server-side time filtering
- Automatic pagination
- Window-level completeness validation
- Private timestamped raw batches
- Existing SQLite loader integration
- Historical coverage recovery
"""

import json
import argparse

from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.ingestion.health_client import GoogleHealthClient
from src.storage.database import get_connection
from src.storage.loader import load_data_type


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"
BACKFILL_DIR = RAW_DIR / "backfill"

WINDOW_HOURS = 6
PAGE_SIZE = 1000
MAX_PAGES = 100


def format_timestamp(value):

    return value.astimezone(
        timezone.utc
    ).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_timestamp(value):

    result = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if result.tzinfo is None:
        raise ValueError(
            "Timestamp must include a timezone."
        )

    return result.astimezone(timezone.utc)


def build_filter(start, end):

    return (
        'heart_rate.sample_time.physical_time '
        f'>= "{format_timestamp(start)}" AND '
        'heart_rate.sample_time.physical_time '
        f'< "{format_timestamp(end)}"'
    )


def validate_window(records, start, end):

    for record in records:

        timestamp = parse_timestamp(
            record["heartRate"]["sampleTime"][
                "physicalTime"
            ]
        )

        if not start <= timestamp < end:

            raise ValueError(
                "Record outside requested window."
            )


def save_batch(payload, start, end):

    BACKFILL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    start_label = start.strftime(
        "%Y%m%dT%H%M%SZ"
    )

    end_label = end.strftime(
        "%Y%m%dT%H%M%SZ"
    )

    filename = (
        f"heart-rate_{start_label}_{end_label}.json"
    )

    path = BACKFILL_DIR / filename
    temp_path = path.with_suffix(".tmp")

    payload["windowStart"] = format_timestamp(start)
    payload["windowEnd"] = format_timestamp(end)

    with open(
        temp_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(payload, file, indent=2)

    temp_path.replace(path)

    return path.relative_to(RAW_DIR).as_posix()


def run_backfill(start, end):

    if start >= end:
        raise ValueError(
            "Start must be earlier than end."
        )

    client = GoogleHealthClient()
    connection = get_connection()

    current = start

    total_loaded = 0
    total_rejected = 0
    completed_windows = 0

    print("\nFitBridge AI - Historical Backfill")
    print("=" * 60)

    print(f"Start: {format_timestamp(start)}")
    print(f"End: {format_timestamp(end)}")
    print(f"Window size: {WINDOW_HOURS} hours")

    try:

        while current < end:

            window_end = min(
                current + timedelta(hours=WINDOW_HOURS),
                end
            )

            print("\nProcessing window:")
            print(
                f"{format_timestamp(current)} -> "
                f"{format_timestamp(window_end)}"
            )

            payload = client.get_data(
                data_type="heart-rate",
                page_size=PAGE_SIZE,
                max_pages=MAX_PAGES,
                filter_expression=build_filter(
                    current,
                    window_end
                )
            )

            if not payload["extractionComplete"]:

                raise RuntimeError(
                    "Incomplete window extraction. "
                    "Backfill stopped."
                )

            validate_window(
                payload["dataPoints"],
                current,
                window_end
            )

            filename = save_batch(
                payload,
                current,
                window_end
            )

            loaded, rejected, _ = load_data_type(
                connection,
                "heart-rate",
                filename,
                "fact_heart_rate"
            )

            total_loaded += loaded
            total_rejected += rejected

            if rejected:

                raise RuntimeError(
                    "Rejected records detected. "
                    "Backfill stopped."
                )

            completed_windows += 1
            current = window_end

    finally:

        client.close()
        connection.close()

    print("\nBackfill Summary")
    print("=" * 60)

    print(f"Completed windows: {completed_windows}")
    print(f"Records processed: {total_loaded:,}")
    print(f"Records rejected: {total_rejected:,}")
    print("Backfill completed successfully.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="FitBridge AI heart rate backfill"
    )

    parser.add_argument(
        "--start",
        required=True
    )

    parser.add_argument(
        "--end",
        required=True
    )

    args = parser.parse_args()

    run_backfill(
        parse_timestamp(args.start),
        parse_timestamp(args.end)
    )
