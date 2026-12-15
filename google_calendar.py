"""Google Calendar login (OAuth) and event creation."""
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from schemas import CalendarEvent

BASE_DIR = Path(__file__).resolve().parent
CREDENTIALS_FILE = BASE_DIR / "credentials.json"  # OAuth client from Google Cloud Console
TOKEN_FILE = BASE_DIR / "token.json"  # Saved login, created on first run

# Only allows managing events. If you change this, delete token.json and log in again.
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def _load_credentials() -> Credentials:
    """Load saved credentials, refreshing them or logging in through the browser if needed."""
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None  # Token revoked or expired for good: log in again
    else:
        creds = None

    if creds is None:
        if not CREDENTIALS_FILE.exists():
            raise FileNotFoundError(
                f"{CREDENTIALS_FILE.name} not found. Download an OAuth 'Desktop app' client "
                "from Google Cloud Console and save it in the project folder."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        creds = flow.run_local_server(port=0)

    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return creds


def get_calendar_service():
    """Return an authenticated Google Calendar API client."""
    return build("calendar", "v3", credentials=_load_credentials())


def create_event(event: CalendarEvent) -> dict:
    """Insert the event into the user's primary calendar and return Google's response."""
    date = event.date
    body = {
        "summary": event.name,
        "start": {
            "dateTime": f"{date.start_date}T{date.start_hour:02d}:{date.start_minute:02d}:00",
            "timeZone": date.time_zone,
        },
        "end": {
            "dateTime": f"{date.end_date}T{date.end_hour:02d}:{date.end_minute:02d}:00",
            "timeZone": date.time_zone,
        },
    }
    if event.location:
        body["location"] = event.location

    return get_calendar_service().events().insert(calendarId="primary", body=body).execute()
