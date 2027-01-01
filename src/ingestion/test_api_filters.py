
"""
FitBridge AI
Google Health API Filter Capability Test

Tests server-side date filtering and
larger page sizes without modifying
raw files or the SQLite database.
"""

from src.ingestion.health_client import (
    GoogleHealthClient,
    BASE_URL
)


TESTS = [
    {
        "data_type": "steps",
        "filter": (
            'steps.interval.start_time '
            '>= "2026-12-29T00:00:00Z" AND '
            'steps.interval.start_time '
            '< "2026-12-30T00:00:00Z"'
        ),
        "page_size": 1000
    },
    {
        "data_type": "heart-rate",
        "filter": (
            'heart_rate.sample_time.physical_time '
            '>= "2026-12-29T00:00:00Z" AND '
            'heart_rate.sample_time.physical_time '
            '< "2026-12-29T06:00:00Z"'
        ),
        "page_size": 1000
    },
    {
        "data_type": "sleep",
        "filter": (
            'sleep.interval.end_time '
            '>= "2026-12-29T00:00:00Z" AND '
            'sleep.interval.end_time '
            '< "2026-12-30T00:00:00Z"'
        ),
        "page_size": 25
    },
    {
        "data_type": "exercise",
        "filter": (
            'exercise.interval.civil_start_time '
            '>= "2026-12-29" AND '
            'exercise.interval.civil_start_time '
            '< "2026-12-30"'
        ),
        "page_size": 25
    }
]


def get_record_time(data_type, record):

    if data_type == "heart-rate":
        return record["heartRate"]["sampleTime"][
            "physicalTime"
        ]

    if data_type == "sleep":
        return record["sleep"]["interval"]["endTime"]

    return record[data_type]["interval"]["startTime"]


def test_filters():

    client = GoogleHealthClient()

    print("\nFitBridge AI - API Filter Test")
    print("=" * 60)

    try:

        for test in TESTS:

            data_type = test["data_type"]

            url = (
                f"{BASE_URL}/users/me/"
                f"dataTypes/{data_type}/dataPoints"
            )

            params = {
                "pageSize": test["page_size"],
                "filter": test["filter"]
            }

            print(f"\nData type: {data_type}")
            print("-" * 60)

            try:

                response = client.session.get(
                    url,
                    params=params,
                    timeout=60
                )

                print(f"HTTP status: {response.status_code}")

                if not response.ok:

                    print("Filter accepted: False")
                    print("Review API error locally.")
                    continue

                payload = response.json()
                records = payload.get("dataPoints", [])

                print("Filter accepted: True")
                print(
                    f"Requested page size: "
                    f"{test['page_size']}"
                )
                print(f"Records returned: {len(records)}")
                print(
                    f"More pages: "
                    f"{bool(payload.get('nextPageToken'))}"
                )

                if records:

                    timestamps = [
                        get_record_time(data_type, record)
                        for record in records
                    ]

                    print(f"First returned: {timestamps[0]}")
                    print(f"Last returned: {timestamps[-1]}")

            except Exception as error:

                print(
                    f"Test failed: "
                    f"{type(error).__name__}"
                )

    finally:

        client.close()

    print("\nAPI filter test completed.")


if __name__ == "__main__":
    test_filters()
