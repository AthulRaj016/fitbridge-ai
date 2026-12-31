
"""
FitBridge AI
Google Health API - Data Ingestion Module
"""

import json
from pathlib import Path

from google.auth.transport.requests import AuthorizedSession
from src.auth.google_auth import get_credentials


BASE_URL = "https://health.googleapis.com/v4"

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = BASE_DIR / "data" / "raw"


class GoogleHealthClient:

    def __init__(self):
        self.credentials = get_credentials()
        self.session = AuthorizedSession(self.credentials)

    def get_data(self, data_type):
        """Retrieve the first page of health records."""

        url = (
            f"{BASE_URL}/users/me/"
            f"dataTypes/{data_type}/dataPoints"
        )

        response = self.session.get(
            url,
            params={"pageSize": 25},
            timeout=30
        )

        response.raise_for_status()

        return response.json()

    def save_raw_data(self, data_type, data):
        """Store raw API responses locally."""

        RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

        file_path = RAW_DATA_DIR / f"{data_type}.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        print(f"Saved: {file_path.name}")


if __name__ == "__main__":

    client = GoogleHealthClient()

    data_types = [
        "steps",
        "heart-rate",
        "sleep",
        "exercise"
    ]

    print("\nFitBridge AI - Health Data Ingestion")
    print("------------------------------------")

    for data_type in data_types:

        try:
            data = client.get_data(data_type)

            records = data.get("dataPoints", [])

            print(f"\nData type: {data_type}")
            print(f"Records retrieved: {len(records)}")

            client.save_raw_data(data_type, data)

        except Exception as error:
            print(f"Failed to retrieve {data_type}: {error}")

    print("\nIngestion completed.")
