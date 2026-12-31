
"""
FitBridge AI
Raw Health Data Schema Profiler

Inspects API response structure without exposing
personal health values.
"""

import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = BASE_DIR / "data" / "raw"


def inspect_schema(value, indent=0):
    """Recursively inspect field names and data types."""

    prefix = " " * indent

    if isinstance(value, dict):
        for key, item in value.items():
            print(f"{prefix}{key}: {type(item).__name__}")

            if isinstance(item, (dict, list)):
                inspect_schema(item, indent + 4)

    elif isinstance(value, list):
        print(f"{prefix}Array length: {len(value)}")

        if value:
            inspect_schema(value[0], indent + 4)


def profile_files():

    print("\nFitBridge AI - Data Profiling")
    print("=" * 45)

    for file_path in sorted(RAW_DATA_DIR.glob("*.json")):

        print(f"\nFILE: {file_path.name}")
        print("-" * 45)

        with open(file_path, encoding="utf-8") as file:
            data = json.load(file)

        records = data.get("dataPoints", [])

        print(f"Records: {len(records)}")
        print(f"File size: {file_path.stat().st_size} bytes")
        print(f"More pages available: {bool(data.get('nextPageToken'))}")

        print("\nResponse schema:")
        inspect_schema(data)


if __name__ == "__main__":
    profile_files()
