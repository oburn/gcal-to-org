"""Textual interaction tests for the room state machine."""

from datetime import datetime

import pytest

from gcal_to_org.models import Attendee, CalendarEvent, RoomResource
from gcal_to_org.tui import RoomApp, ViewState
from tests.conftest import make_event


class RoomGateway:
    """Gateway with distinct historical and upcoming event pages."""

    def __init__(self, *, conflict: bool = False) -> None:
        self.calls = 0
        self.conflict = conflict
        self.room = RoomResource(
            email="room@example.com",
            display_name="SYD 363 George St-28-28.11 Zoom Banks (8)",
        )
        self.booked = False

    def list_events(
        self,
        time_min: datetime,
        time_max: datetime,
        *,
        order_by_start: bool,
    ) -> tuple[CalendarEvent, ...]:
        del time_min, time_max, order_by_start
        self.calls += 1
        if self.calls == 1:
            return (
                make_event(
                    event_id="history",
                    attendees=(
                        Attendee(self_=True, response_status="accepted"),
                        Attendee(
                            email=self.room.email,
                            display_name=self.room.display_name,
                            resource=True,
                        ),
                    ),
                ),
            )
        return (make_event(event_id="upcoming"),)

    def available_rooms(
        self,
        time_min: str,
        time_max: str,
        rooms: tuple[RoomResource, ...],
    ) -> tuple[RoomResource, ...]:
        assert time_min < time_max
        assert rooms == (self.room,)
        return rooms

    def book_room(self, event_id: str, room: RoomResource) -> None:
        assert event_id == "upcoming"
        assert room == self.room
        self.booked = True


@pytest.mark.asyncio
async def test_selects_and_books_a_room(now: datetime) -> None:
    gateway = RoomGateway()
    application = RoomApp(gateway, now, 90, 14)
    async with application.run_test(size=(100, 30)) as pilot:
        await pilot.pause()
        assert application.state is ViewState.EVENTS
        await pilot.press("enter")
        await pilot.pause()
        assert application.state is ViewState.ROOMS
        await pilot.press("enter")
        await pilot.pause()
        assert application.state is ViewState.EVENTS
        assert not application.events
        assert gateway.booked


@pytest.mark.asyncio
async def test_room_screen_can_return_without_booking(now: datetime) -> None:
    gateway = RoomGateway()
    application = RoomApp(gateway, now, 90, 14)
    async with application.run_test(size=(100, 30)) as pilot:
        await pilot.pause()
        await pilot.press("enter")
        await pilot.pause()
        await pilot.press("escape")
        assert application.state is ViewState.EVENTS
        assert not gateway.booked
