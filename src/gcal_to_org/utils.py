"""Shared calendar-event and Sydney meeting-room utilities."""

import re
from datetime import datetime

from gcal_to_org.models import Attendee, CalendarEvent

ROOM_DISPLAY_PREFIX = "SYD 363 George St-"

_ROOM_PREFIX_RE = re.compile(r"^[^-]*-[^-]*-")
_ROOM_SUFFIX_RE = re.compile(r" +\(.*$")
_COLLAB_RE = re.compile(r"Collab Studio - ")


def parse_event_datetime(value: str) -> datetime:
    """Parse an RFC3339 timestamp, including the UTC Z suffix."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def self_attendee(event: CalendarEvent) -> Attendee | None:
    """Return the attendee representing the authenticated user."""
    return next((attendee for attendee in event.attendees if attendee.self_), None)


def relevant_event(event: CalendarEvent) -> bool:
    """Return whether an event belongs in either application workflow."""
    attendee = self_attendee(event)
    if (
        attendee is None
        or event.status == "cancelled"
        or not event.summary
        or event.start.date_time is None
        or not event.attendees
    ):
        return False
    return attendee.response_status not in {"tentative", "declined"}


def format_room_name(display_name: str) -> str:
    """Shorten a Sydney office resource name for display."""
    output = _ROOM_PREFIX_RE.sub("", display_name)
    output = _ROOM_SUFFIX_RE.sub("", output)
    return _COLLAB_RE.sub("", output)


def accepted_room(event: CalendarEvent) -> Attendee | None:
    """Return the accepted Sydney room attached to an event, if present."""
    return next(
        (
            attendee
            for attendee in event.attendees
            if attendee.resource
            and attendee.response_status == "accepted"
            and attendee.display_name.startswith(ROOM_DISPLAY_PREFIX)
        ),
        None,
    )
