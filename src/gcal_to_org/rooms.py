"""Sydney meeting-room business rules."""

from datetime import datetime, timedelta

from gcal_to_org.gateway import CalendarGateway
from gcal_to_org.generate import (
    LAPTOP_ROOM,
    ROOM_DISPLAY_PREFIX,
    event_room,
    format_room_name,
    relevant_event,
)
from gcal_to_org.models import CalendarEvent, RoomResource

DEFAULT_ROOM_BACK_DAYS = 90
DEFAULT_ROOM_FORWARD_DAYS = 14


def is_level_28_or_30(display_name: str) -> bool:
    """Return whether a Sydney resource is on a supported level."""
    suffix = display_name.removeprefix(ROOM_DISPLAY_PREFIX)
    return suffix.startswith(("28-", "30-"))


def mine_room_resources(events: tuple[CalendarEvent, ...]) -> tuple[RoomResource, ...]:
    """Find unique supported room resources in historical events."""
    seen: dict[str, str] = {}
    for event in events:
        for attendee in event.attendees:
            if (
                attendee.resource
                and attendee.display_name.startswith(ROOM_DISPLAY_PREFIX)
                and is_level_28_or_30(attendee.display_name)
            ):
                seen[attendee.email] = attendee.display_name
    return tuple(RoomResource(email=email, display_name=name) for email, name in seen.items())


def events_without_rooms(events: tuple[CalendarEvent, ...]) -> tuple[CalendarEvent, ...]:
    """Filter upcoming relevant events that lack an accepted Sydney room."""
    return tuple(
        event for event in events if relevant_event(event) and event_room(event) == LAPTOP_ROOM
    )


def sort_rooms(rooms: tuple[RoomResource, ...]) -> tuple[RoomResource, ...]:
    """Put Zoom rooms first, then sort by shortened display name."""
    return tuple(
        sorted(
            rooms,
            key=lambda room: (
                "Zoom" not in room.display_name,
                format_room_name(room.display_name),
            ),
        )
    )


def load_room_data(
    gateway: CalendarGateway,
    now: datetime,
    back_days: int,
    forward_days: int,
) -> tuple[tuple[RoomResource, ...], tuple[CalendarEvent, ...]]:
    """Load known rooms and upcoming events for the TUI."""
    historical = gateway.list_events(now - timedelta(days=back_days), now, order_by_start=False)
    upcoming = gateway.list_events(now, now + timedelta(days=forward_days), order_by_start=True)
    return mine_room_resources(historical), events_without_rooms(upcoming)
