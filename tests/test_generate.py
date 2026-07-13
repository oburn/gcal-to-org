"""Org generation tests."""

from datetime import datetime
from pathlib import Path

from gcal_to_org.generate import (
    ORG_HEADER,
    atomic_write,
    event_to_org,
    generate_org,
    render_org,
    sanitize_summary,
)
from gcal_to_org.models import Attendee, CalendarEvent, RoomResource
from tests.conftest import make_event


class FakeGateway:
    """In-memory gateway used by generation tests."""

    def __init__(self, events: tuple[CalendarEvent, ...] = ()) -> None:
        self.events = events
        self.order_by_start = False
        self.booked: tuple[str, RoomResource] | None = None

    def list_events(
        self,
        time_min: datetime,
        time_max: datetime,
        *,
        order_by_start: bool,
    ) -> tuple[CalendarEvent, ...]:
        assert time_min < time_max
        self.order_by_start = order_by_start
        return self.events

    def available_rooms(
        self,
        time_min: str,
        time_max: str,
        rooms: tuple[RoomResource, ...],
    ) -> tuple[RoomResource, ...]:
        assert time_min < time_max
        return rooms

    def book_room(self, event_id: str, room: RoomResource) -> None:
        self.booked = (event_id, room)


def test_event_to_org_formats_expected_output(now: datetime) -> None:
    event = make_event(
        attendees=(
            Attendee(self_=True, response_status="accepted", optional=True),
            Attendee(response_status="needsAction"),
            Attendee(
                email="room@example.com",
                display_name="SYD 363 George St-28-28.11 Collab Studio - Banks (8) [Zoom]",
                resource=True,
                response_status="accepted",
            ),
        )
    )

    assert event_to_org(event, now) == (
        "** ❓⚠️ [[https://calendar.google.com/event?eid=1][Planning]] "
        "/28.11 Banks/ 09:00-09:30 <2026-07-14 Tue>\n"
    )


def test_invitation_and_past_warning_rules(now: datetime) -> None:
    needs_action = make_event(
        attendees=(
            Attendee(self_=True, response_status="needsAction"),
            Attendee(response_status="accepted"),
        )
    )
    past = make_event(
        start="2026-07-12T09:00:00+10:00",
        end="2026-07-12T09:30:00+10:00",
        attendees=(
            Attendee(self_=True, response_status="needsAction"),
            Attendee(response_status="needsAction"),
        ),
    )
    assert "⚠️⚠️" in event_to_org(needs_action, now)
    assert "⚠️" not in event_to_org(past, now)


def test_render_org_preserves_brackets_and_sanitizes_line_breaks(now: datetime) -> None:
    event = make_event(summary="Review [draft]\nnext")
    output = render_org((event,), now)
    assert output.startswith(ORG_HEADER)
    assert "Review [draft] next" in output
    assert sanitize_summary("a\r\nb") == "a b"


def test_atomic_write_replaces_existing_file(tmp_path: Path) -> None:
    destination = tmp_path / "calendar.org"
    destination.write_text("old", encoding="utf-8")
    atomic_write(destination, "new")
    assert destination.read_text(encoding="utf-8") == "new"


def test_generate_requests_ordering_and_writes_file(tmp_path: Path, now: datetime) -> None:
    gateway = FakeGateway((make_event(),))
    output = tmp_path / "calendar.org"
    generate_org(gateway, output, now, 1, 2)
    assert gateway.order_by_start
    assert "Planning" in output.read_text(encoding="utf-8")
