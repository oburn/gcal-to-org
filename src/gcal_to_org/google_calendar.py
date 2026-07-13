# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportMissingTypeStubs=false
"""Google SDK adapter and the application's only dynamic-typing boundary."""

import hashlib
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from pydantic import ValidationError

from gcal_to_org.gateway import BookingConflictError
from gcal_to_org.models import CalendarEvent, FreeBusyResponse, RoomResource

SCOPES: tuple[str, ...] = (
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.freebusy",
)
PRIMARY_CALENDAR_ID = "primary"
FREE_BUSY_BATCH_SIZE = 50
READ_RETRIES = 3


class GoogleCalendarGateway:
    """Calendar gateway implemented with Google's dynamic Python SDK."""

    def __init__(self, store_dir: Path, client_secret_path: Path) -> None:
        self._store_dir = store_dir.expanduser()
        self._store_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._client_secret_path = client_secret_path.expanduser()
        self._token_path = self._token_cache_path()
        self._credentials = self._load_credentials()
        self._service: Any = build(
            "calendar", "v3", credentials=self._credentials, cache_discovery=False
        )

    def _token_cache_path(self) -> Path:
        if not self._client_secret_path.is_file():
            msg = f"OAuth client secrets file not found: {self._client_secret_path.resolve()}"
            raise FileNotFoundError(msg)
        digest = hashlib.sha256()
        digest.update(self._client_secret_path.read_bytes())
        digest.update(" ".join(SCOPES).encode())
        return self._store_dir / f"token-{digest.hexdigest()[:16]}.json"

    def _load_credentials(self) -> Credentials:
        credentials: Credentials | None = None
        if self._token_path.is_file():
            credentials = Credentials.from_authorized_user_file(str(self._token_path), SCOPES)
        if credentials is not None and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            self._save_credentials(credentials)
        if credentials is None or not credentials.valid:
            flow: Any = InstalledAppFlow.from_client_secrets_file(
                str(self._client_secret_path), scopes=SCOPES
            )
            credentials = cast(Credentials, flow.run_local_server(port=0, open_browser=True))
            self._save_credentials(credentials)
        return credentials

    def _save_credentials(self, credentials: Credentials) -> None:
        fd, temporary_name = tempfile.mkstemp(dir=self._store_dir, prefix=".token-")
        temporary_path = Path(temporary_name)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as token_file:
                token_file.write(credentials.to_json())
                token_file.write("\n")
            temporary_path.replace(self._token_path)
        except BaseException:
            temporary_path.unlink(missing_ok=True)
            raise

    def _execute_read(self, request: Any) -> Any:
        response: Any = request.execute(num_retries=READ_RETRIES)
        if self._credentials.valid:
            self._save_credentials(self._credentials)
        return response

    def list_events(
        self,
        time_min: datetime,
        time_max: datetime,
        *,
        order_by_start: bool,
    ) -> tuple[CalendarEvent, ...]:
        events: list[CalendarEvent] = []
        page_token: str | None = None
        while True:
            parameters: dict[str, Any] = {
                "calendarId": PRIMARY_CALENDAR_ID,
                "singleEvents": True,
                "timeMin": time_min.isoformat(),
                "timeMax": time_max.isoformat(),
                "pageToken": page_token,
            }
            if order_by_start:
                parameters["orderBy"] = "startTime"
            raw_page: Any = self._execute_read(self._service.events().list(**parameters))
            try:
                raw_items: Any = raw_page.get("items", [])
                events.extend(CalendarEvent.model_validate(item) for item in raw_items)
            except ValidationError as error:
                msg = "Google Calendar returned an invalid event"
                raise RuntimeError(msg) from error
            next_token: Any = raw_page.get("nextPageToken")
            page_token = next_token if isinstance(next_token, str) else None
            if page_token is None:
                return tuple(events)

    def available_rooms(
        self,
        time_min: str,
        time_max: str,
        rooms: tuple[RoomResource, ...],
    ) -> tuple[RoomResource, ...]:
        available: list[RoomResource] = []
        for offset in range(0, len(rooms), FREE_BUSY_BATCH_SIZE):
            batch = rooms[offset : offset + FREE_BUSY_BATCH_SIZE]
            body: dict[str, Any] = {
                "timeMin": time_min,
                "timeMax": time_max,
                "items": [{"id": room.email} for room in batch],
            }
            raw: Any = self._execute_read(self._service.freebusy().query(body=body))
            try:
                response = FreeBusyResponse.model_validate(raw)
            except ValidationError as error:
                msg = "Google Calendar returned invalid free/busy data"
                raise RuntimeError(msg) from error
            for room in batch:
                calendar = response.calendars.get(room.email)
                if calendar is None or not calendar.busy:
                    available.append(room)
        return tuple(available)

    def book_room(self, event_id: str, room: RoomResource) -> None:
        raw_event: Any = self._execute_read(
            self._service.events().get(calendarId=PRIMARY_CALENDAR_ID, eventId=event_id)
        )
        try:
            event = CalendarEvent.model_validate(raw_event)
        except ValidationError as error:
            msg = "Google Calendar returned an invalid event before booking"
            raise RuntimeError(msg) from error
        if any(
            attendee.resource and attendee.response_status == "accepted"
            for attendee in event.attendees
        ):
            msg = "The event already has an accepted room resource"
            raise BookingConflictError(msg)

        attendees: list[dict[str, Any]] = [
            {
                "email": attendee.email,
                "displayName": attendee.display_name,
                "resource": attendee.resource,
                "responseStatus": attendee.response_status,
                "self": attendee.self_,
                "optional": attendee.optional,
            }
            for attendee in event.attendees
        ]
        attendees.append({"email": room.email, "displayName": room.display_name, "resource": True})
        request: Any = self._service.events().patch(
            calendarId=PRIMARY_CALENDAR_ID,
            eventId=event.id,
            body={"attendees": attendees},
            sendUpdates="none",
        )
        if event.etag:
            request.headers["If-Match"] = event.etag
        try:
            request.execute(num_retries=0)
        except Exception as error:
            status: Any = getattr(getattr(error, "resp", None), "status", None)
            if status in {409, 412}:
                msg = "The event changed before the room could be booked"
                raise BookingConflictError(msg) from error
            raise


def validate_client_secret(path: Path) -> None:
    """Fail early if the local OAuth file is absent or not valid JSON."""
    expanded_path = path.expanduser()
    if not expanded_path.is_file():
        msg = f"OAuth client secrets file not found: {expanded_path.resolve()}"
        raise FileNotFoundError(msg)
    try:
        json.loads(expanded_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        msg = f"Invalid OAuth client secrets JSON: {expanded_path.resolve()}"
        raise ValueError(msg) from error
