"""Typed fake gateway and generation orchestration tests."""

from datetime import datetime
from pathlib import Path

from gcal_to_org.generate import generate_org
from gcal_to_org.models import CalendarEvent, RoomResource
from tests.conftest import make_event


class FakeGateway:
    """In-memory gateway used by core tests."""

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


def test_generate_requests_ordering_and_writes_file(tmp_path: Path, now: datetime) -> None:
    gateway = FakeGateway((make_event(),))
    output = tmp_path / "calendar.org"
    generate_org(gateway, output, now, 1, 2)
    assert gateway.order_by_start
    assert "Planning" in output.read_text(encoding="utf-8")
