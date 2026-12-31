
"""
FitBridge AI
Google Health API - OAuth 2.0 Authentication Module
"""

from pathlib import Path

from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow


# Project configuration
BASE_DIR = Path(__file__).resolve().parents[2]

CREDENTIALS_FILE = BASE_DIR / "config" / "credentials.json"
TOKEN_FILE = BASE_DIR / "config" / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/googlehealth.activity_and_fitness.readonly",
    "https://www.googleapis.com/auth/googlehealth.health_metrics_and_measurements.readonly",
    "https://www.googleapis.com/auth/googlehealth.sleep.readonly",
]


def get_credentials():
    """Authenticate and return valid Google OAuth credentials."""

    creds = None

    # Load existing authorization
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(
            str(TOKEN_FILE), SCOPES
        )

    # Refresh expired credentials
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            print("Access token refreshed successfully.")
        except RefreshError:
            creds = None

    # Authenticate a new user
    if not creds or not creds.valid:

        if not CREDENTIALS_FILE.exists():
            raise FileNotFoundError(
                "Missing config/credentials.json"
            )

        print("Starting Google OAuth authentication...")

        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE), SCOPES
        )

        creds = flow.run_local_server(
            port=0,
            access_type="offline",
            prompt="consent"
        )

    # Save credentials privately
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)

    TOKEN_FILE.write_text(
        creds.to_json(),
        encoding="utf-8"
    )

    return creds


if __name__ == "__main__":
    credentials = get_credentials()

    print("\nFitBridge AI - Authentication Status")
    print("------------------------------------")
    print(f"Authenticated: {credentials.valid}")
    print(f"Refresh token available: {bool(credentials.refresh_token)}")
    print("Credentials stored securely outside Git tracking.")
