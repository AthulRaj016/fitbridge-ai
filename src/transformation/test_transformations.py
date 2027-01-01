
"""
FitBridge AI
Transformation Smoke Test

Tests actual local data without exposing
personal health measurements.
"""

import json
from pathlib import Path
from collections import Counter

from src.transformation.transformers import (
    TRANSFORMERS,
    transform_sleep_stages
)


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"

FILES = {
    "steps": "steps.json",
    "heart-rate": "heart-rate.partial.json",
    "sleep": "sleep.json",
    "exercise": "exercise.json"
}


def run_tests():

    print("\nFitBridge AI - Transformation Test")
    print("=" * 50)

    total_success = 0
    total_failed = 0

    for data_type, filename in FILES.items():

        with open(
            RAW_DIR / filename,
            encoding="utf-8"
        ) as file:
            payload = json.load(file)

        records = payload.get("dataPoints", [])

        success = 0
        failed = 0
        stage_count = 0

        errors = Counter()
        record_ids = set()
        duplicates = 0

        transformer = TRANSFORMERS[data_type]

        for record in records:

            try:

                result = transformer(record)

                stages = []

                if data_type == "sleep":
                    stages = transform_sleep_stages(
                        record,
                        result["record_id"]
                    )

                record_id = result["record_id"]

                if record_id in record_ids:
                    duplicates += 1

                record_ids.add(record_id)
                stage_count += len(stages)

                success += 1

            except Exception as error:

                failed += 1
                errors[type(error).__name__] += 1

        total_success += success
        total_failed += failed

        print(f"\nData type: {data_type}")
        print(f"Source file: {filename}")
        print(
            "Extraction complete:",
            payload.get("extractionComplete", "Unknown")
        )
        print(f"Input records: {len(records)}")
        print(f"Transformed: {success}")
        print(f"Failed: {failed}")
        print(f"Duplicate IDs: {duplicates}")

        if data_type == "sleep":
            print(f"Sleep stages: {stage_count}")

        if errors:
            print(f"Error types: {dict(errors)}")

    print("\nTransformation Summary")
    print("=" * 50)
    print(f"Successful: {total_success}")
    print(f"Failed: {total_failed}")

    if total_failed:
        raise SystemExit(1)


if __name__ == "__main__":
    run_tests()
