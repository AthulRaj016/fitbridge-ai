
"""
FitBridge AI
Google Health API - Data Ingestion Engine

Features:
- OAuth 2.0 authentication
- Automatic pagination
- Retry and exponential backoff
- Structured logging
- Atomic file storage
- Extraction completeness validation
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from google.auth.transport.requests import AuthorizedSession

from src.auth.google_auth import get_credentials


BASE_URL = "https://health.googleapis.com/v4"
BASE_DIR = Path(__file__).resolve().parents[2]

RAW_DATA_DIR = BASE_DIR / "data" / "raw"
LOG_DIR = BASE_DIR / "logs"

DATA_TYPES = [
    "steps",
    "heart-rate",
    "sleep",
    "exercise",
]

LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(
            LOG_DIR / "ingestion.log",
            encoding="utf-8"
        ),
    ]
)

logger = logging.getLogger(__name__)


class GoogleHealthClient:

    def __init__(self):

        self.credentials = get_credentials()
        self.session = AuthorizedSession(self.credentials)

        retry_strategy = Retry(
            total=3,
            backoff_factor=2,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"],
            respect_retry_after_header=True
        )

        self.session.mount(
            "https://",
            HTTPAdapter(max_retries=retry_strategy)
        )

    def get_data(
        self,
        data_type,
        page_size=1000,
        max_pages=100,
        filter_expression=None
):

        """Retrieve paginated health records."""

        url = (
            f"{BASE_URL}/users/me/"
            f"dataTypes/{data_type}/dataPoints"
        )

        all_records = []
        page_token = None
        seen_tokens = set()
        page_number = 0

        while page_number < max_pages:

            params = {"pageSize": page_size}

            if filter_expression:
                params["filter"] = filter_expression

            if page_token:
                params["pageToken"] = page_token

            response = self.session.get(
                url,
                params=params,
                timeout=60
            )

            response.raise_for_status()
            payload = response.json()

            records = payload.get("dataPoints", [])

            if not isinstance(records, list):
                raise ValueError("Invalid API response schema.")

            all_records.extend(records)
            page_number += 1

            logger.info(
                "%s | Page %s | Records: %s | Total: %s",
                data_type,
                page_number,
                len(records),
                len(all_records)
            )

            page_token = payload.get("nextPageToken")

            if not page_token:
                break

            if page_token in seen_tokens:
                raise RuntimeError(
                    "Repeated pagination token detected."
                )

            seen_tokens.add(page_token)

        return {
            "dataType": data_type,
            "extractedAt": datetime.now(
                timezone.utc
            ).isoformat(),
            "recordCount": len(all_records),
            "pagesRetrieved": page_number,
            "extractionComplete": not bool(page_token),
            "dataPoints": all_records
        }

    def save_raw_data(self, data_type, data):

        """Persist complete and partial extracts separately."""

        RAW_DATA_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        if data["extractionComplete"]:
            filename = f"{data_type}.json"
        else:
            filename = f"{data_type}.partial.json"

        file_path = RAW_DATA_DIR / filename
        temp_path = file_path.with_suffix(".tmp")

        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)

        temp_path.replace(file_path)

        logger.info("Saved: %s", file_path.name)

    def close(self):
        self.session.close()


def run_ingestion():

    client = GoogleHealthClient()

    successful = 0
    incomplete = 0
    failed = 0
    total_records = 0

    print("\nFitBridge AI - Data Ingestion")
    print("=" * 50)

    try:

        for data_type in DATA_TYPES:

            try:

                data = client.get_data(data_type)
                client.save_raw_data(data_type, data)

                total_records += data["recordCount"]

                if data["extractionComplete"]:
                    successful += 1
                else:
                    incomplete += 1
                    logger.warning(
                        "%s reached the pagination limit.",
                        data_type
                    )

                print(f"\nData type: {data_type}")
                print(f"Records: {data['recordCount']}")
                print(f"Pages: {data['pagesRetrieved']}")
                print(f"Complete: {data['extractionComplete']}")

            except Exception as error:

                failed += 1

                logger.error(
                    "%s failed: %s",
                    data_type,
                    type(error).__name__
                )

    finally:
        client.close()

    print("\nIngestion Summary")
    print("=" * 50)
    print(f"Total records retrieved: {total_records}")
    print(f"Successful: {successful}")
    print(f"Incomplete: {incomplete}")
    print(f"Failed: {failed}")

    if failed or incomplete:
        raise SystemExit(1)


if __name__ == "__main__":
    run_ingestion()
