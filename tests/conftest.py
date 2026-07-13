"""Shared typed test helpers."""

from datetime import datetime

import pytest

from gcal_to_org.models import Attendee, CalendarEvent, EventTime


@pytest.fixture
def now() -> datetime:
    """Return a stable aware test time."""
    return datetime.fromisoformat("2026-07-13T10:00:00+10:00")


def make_event(
    *,
    event_id: str = "event-1",
    summary: str = "Planning",
    start: str = "2026-07-14T09:00:00+10:00",
    end: str = "2026-07-14T09:30:00+10:00",
    attendees: tuple[Attendee, ...] | None = None,
    status: str = "confirmed",
) -> CalendarEvent:
    """Build a representative timed event."""
    people = attendees or (
        Attendee(email="me@example.com", self_=True, response_status="accepted"),
        Attendee(email="other@example.com", response_status="accepted"),
    )
    return CalendarEvent(
        id=event_id,
        etag='"etag"',
        status=status,
        html_link="https://calendar.google.com/event?eid=1",
        summary=summary,
        start=EventTime(date_time=start),
        end=EventTime(date_time=end),
        attendees=people,
    )
