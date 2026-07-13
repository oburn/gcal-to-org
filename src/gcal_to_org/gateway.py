"""Typed boundary for Calendar operations."""

from datetime import datetime
from typing import Protocol

from gcal_to_org.models import CalendarEvent, RoomResource


class CalendarGateway(Protocol):
    """Operations used by the application core."""

    def list_events(
        self,
        time_min: datetime,
        time_max: datetime,
        *,
        order_by_start: bool,
    ) -> tuple[CalendarEvent, ...]: ...

    def available_rooms(
        self,
        time_min: str,
        time_max: str,
        rooms: tuple[RoomResource, ...],
    ) -> tuple[RoomResource, ...]: ...

    def book_room(self, event_id: str, room: RoomResource) -> None: ...


class BookingConflictError(RuntimeError):
    """Raised when an event changed or gained a room before booking."""
