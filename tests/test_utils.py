"""Tests for shared event and room utilities."""

from datetime import UTC, datetime

from gcal_to_org.models import Attendee, CalendarEvent, EventTime
from gcal_to_org.utils import (
    accepted_room,
    format_room_name,
    parse_event_datetime,
    relevant_event,
    self_attendee,
)
from tests.conftest import make_event


def test_parse_event_datetime_accepts_utc_suffix() -> None:
    assert parse_event_datetime("2026-07-14T09:30:00Z") == datetime(2026, 7, 14, 9, 30, tzinfo=UTC)


def test_self_attendee_returns_authenticated_attendee() -> None:
    authenticated = Attendee(email="me@example.com", self_=True, response_status="accepted")
    event = make_event(
        attendees=(
            Attendee(email="other@example.com", response_status="accepted"),
            authenticated,
        )
    )
    assert self_attendee(event) == authenticated


def test_relevant_event_filters_declined_cancelled_and_all_day() -> None:
    declined = make_event(attendees=(Attendee(self_=True, response_status="declined"),))
    cancelled = make_event(status="cancelled")
    all_day = CalendarEvent(
        id="day",
        summary="Holiday",
        status="confirmed",
        start=EventTime(date="2026-07-14"),
        end=EventTime(date="2026-07-15"),
        attendees=(Attendee(self_=True, response_status="accepted"),),
    )
    assert not relevant_event(declined)
    assert not relevant_event(cancelled)
    assert not relevant_event(all_day)


def test_format_room_name_removes_resource_decoration() -> None:
    display_name = "SYD 363 George St-28-28.11 Collab Studio - Banks (8) [Zoom]"
    assert format_room_name(display_name) == "28.11 Banks"


def test_accepted_room_returns_only_an_accepted_sydney_resource() -> None:
    accepted = Attendee(
        email="accepted@example.com",
        display_name="SYD 363 George St-28-28.11 Banks (8)",
        resource=True,
        response_status="accepted",
    )
    event = make_event(
        attendees=(
            Attendee(self_=True, response_status="accepted"),
            Attendee(
                email="declined@example.com",
                display_name="SYD 363 George St-30-30.01 Other (8)",
                resource=True,
                response_status="declined",
            ),
            Attendee(
                email="elsewhere@example.com",
                display_name="Other office room",
                resource=True,
                response_status="accepted",
            ),
            accepted,
        )
    )
    assert accepted_room(event) == accepted
    assert accepted_room(make_event()) is None
