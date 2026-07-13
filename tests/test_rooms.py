"""Parity tests for Sydney room rules."""

from gcal_to_org.models import Attendee, RoomResource
from gcal_to_org.rooms import (
    events_without_rooms,
    is_level_28_or_30,
    mine_room_resources,
    sort_rooms,
)
from tests.conftest import make_event


def test_mines_only_unique_level_28_and_30_rooms() -> None:
    event = make_event(
        attendees=(
            Attendee(self_=True, response_status="accepted"),
            Attendee(
                email="28@example.com",
                display_name="SYD 363 George St-28-28.11 Banks (8)",
                resource=True,
            ),
            Attendee(
                email="29@example.com",
                display_name="SYD 363 George St-29-29.01 Other (8)",
                resource=True,
            ),
        )
    )
    assert mine_room_resources((event,)) == (
        RoomResource(email="28@example.com", display_name="SYD 363 George St-28-28.11 Banks (8)"),
    )
    assert is_level_28_or_30("SYD 363 George St-30-30.02 Zoom (4)")


def test_events_without_rooms_and_room_sorting() -> None:
    no_room = make_event(event_id="none")
    with_room = make_event(
        event_id="room",
        attendees=(
            Attendee(self_=True, response_status="accepted"),
            Attendee(
                display_name="SYD 363 George St-28-28.11 Banks (8)",
                resource=True,
                response_status="accepted",
            ),
        ),
    )
    assert events_without_rooms((no_room, with_room)) == (no_room,)

    rooms = (
        RoomResource(email="a", display_name="SYD 363 George St-28-28.01 Alpha (4)"),
        RoomResource(email="z", display_name="SYD 363 George St-30-30.01 Zoom Zed (4)"),
    )
    assert sort_rooms(rooms)[0].email == "z"
