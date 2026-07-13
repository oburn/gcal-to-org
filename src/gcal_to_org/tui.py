"""Textual interface for finding and booking rooms."""

import asyncio
from datetime import datetime
from enum import Enum, auto

from textual import events
from textual.app import App, ComposeResult
from textual.widgets import Static

from gcal_to_org.gateway import BookingConflictError, CalendarGateway
from gcal_to_org.generate import format_room_name, parse_event_datetime
from gcal_to_org.models import CalendarEvent, RoomResource
from gcal_to_org.rooms import load_room_data, sort_rooms

_SPINNER_FRAMES: tuple[str, ...] = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


class ViewState(Enum):
    """Current room UI state."""

    LOADING = auto()
    EVENTS = auto()
    LOADING_ROOMS = auto()
    ROOMS = auto()
    BOOKING = auto()
    ERROR = auto()


class RoomApp(App[None]):
    """Full-screen room selection application."""

    CSS = """
    Screen { padding: 1 2; }
    #body { width: 100%; height: 100%; }
    """

    def __init__(
        self,
        gateway: CalendarGateway,
        now: datetime,
        back_days: int,
        forward_days: int,
    ) -> None:
        super().__init__()
        self.gateway = gateway
        self.now = now
        self.back_days = back_days
        self.forward_days = forward_days
        self.state = ViewState.LOADING
        self.spinner_frame = 0
        self.known_rooms: tuple[RoomResource, ...] = ()
        self.events: tuple[CalendarEvent, ...] = ()
        self.event_cursor = 0
        self.selected_event: CalendarEvent | None = None
        self.available: tuple[RoomResource, ...] = ()
        self.room_cursor = 0
        self.message = ""

    def compose(self) -> ComposeResult:
        """Create the single text surface used by the state machine."""
        yield Static(id="body", markup=False)

    async def on_mount(self) -> None:
        """Load initial event and resource data without blocking the UI."""
        self.set_interval(0.1, self._tick)
        self._render()
        try:
            self.known_rooms, self.events = await asyncio.to_thread(
                load_room_data,
                self.gateway,
                self.now,
                self.back_days,
                self.forward_days,
            )
            self.state = ViewState.EVENTS
        except Exception as error:
            self.state = ViewState.ERROR
            self.message = str(error)
        self._render()

    def _tick(self) -> None:
        if self.state in {ViewState.LOADING, ViewState.LOADING_ROOMS, ViewState.BOOKING}:
            self.spinner_frame = (self.spinner_frame + 1) % len(_SPINNER_FRAMES)
            self._render()

    async def on_key(self, event: events.Key) -> None:
        """Handle the compatibility keyboard controls."""
        key = event.key
        if key in {"q", "ctrl+c"}:
            self.exit()
            return
        if self.state is ViewState.ERROR:
            self.exit()
            return
        if self.state is ViewState.EVENTS:
            if key in {"j", "down"} and self.event_cursor < len(self.events) - 1:
                self.event_cursor += 1
            elif key in {"k", "up"} and self.event_cursor > 0:
                self.event_cursor -= 1
            elif key == "enter" and self.events:
                await self._select_event()
        elif self.state is ViewState.ROOMS:
            if key == "escape":
                self.state = ViewState.EVENTS
                self.selected_event = None
            elif key in {"j", "down"} and self.room_cursor < len(self.available) - 1:
                self.room_cursor += 1
            elif key in {"k", "up"} and self.room_cursor > 0:
                self.room_cursor -= 1
            elif key == "enter" and self.available:
                await self._book_selected_room()
        self._render()

    async def _select_event(self) -> None:
        self.selected_event = self.events[self.event_cursor]
        self.state = ViewState.LOADING_ROOMS
        self.spinner_frame = 0
        self._render()
        event = self.selected_event
        if event.start.date_time is None or event.end.date_time is None:
            self.state = ViewState.ERROR
            self.message = "Selected event has incomplete times"
            return
        try:
            rooms = await asyncio.to_thread(
                self.gateway.available_rooms,
                event.start.date_time,
                event.end.date_time,
                self.known_rooms,
            )
            self.available = sort_rooms(rooms)
            self.room_cursor = 0
            self.state = ViewState.ROOMS
        except Exception as error:
            self.state = ViewState.ERROR
            self.message = str(error)

    async def _book_selected_room(self) -> None:
        event = self.selected_event
        if event is None:
            return
        room = self.available[self.room_cursor]
        self.state = ViewState.BOOKING
        self.spinner_frame = 0
        self._render()
        try:
            await asyncio.to_thread(self.gateway.book_room, event.id, room)
        except BookingConflictError as error:
            self.state = ViewState.EVENTS
            self.selected_event = None
            self.message = str(error)
            return
        except Exception as error:
            self.state = ViewState.ERROR
            self.message = str(error)
            return
        self.events = tuple(candidate for candidate in self.events if candidate.id != event.id)
        if self.event_cursor >= len(self.events) and self.event_cursor > 0:
            self.event_cursor -= 1
        self.selected_event = None
        self.message = f"Booked {format_room_name(room.display_name)}"
        self.state = ViewState.EVENTS

    def _render(self) -> None:
        body = self.query_one("#body", Static)
        frame = _SPINNER_FRAMES[self.spinner_frame]
        if self.state is ViewState.LOADING:
            output = f"\n  {frame} Loading events…\n"
        elif self.state is ViewState.EVENTS:
            lines = ["Events without rooms", ""]
            if self.message:
                lines.extend((self.message, ""))
            if not self.events:
                lines.append("  All events have rooms booked.")
            for index, event in enumerate(self.events):
                lines.append(self._event_line(event, index == self.event_cursor))
            lines.extend(("", "j/k: move  enter: pick  q: quit"))
            output = "\n".join(lines)
        elif self.state is ViewState.LOADING_ROOMS:
            event = self.selected_event
            summary = "" if event is None else event.summary
            output = f"\n  {frame} Loading rooms for {summary}…\n"
        elif self.state is ViewState.ROOMS:
            event = self.selected_event
            header = "Available rooms" if event is None else f"Available rooms — {event.summary}"
            lines = [header, ""]
            if not self.available:
                lines.append("  No rooms available on L28/L30.")
            for index, room in enumerate(self.available):
                prefix = "> " if index == self.room_cursor else "  "
                zoom = "  [Zoom]" if "Zoom" in room.display_name else ""
                lines.append(f"{prefix}{format_room_name(room.display_name)}{zoom}")
            lines.extend(("", "j/k: move  enter: book  esc: back  q: quit"))
            output = "\n".join(lines)
        elif self.state is ViewState.BOOKING:
            room = self.available[self.room_cursor]
            output = f"\n  {frame} Booking {format_room_name(room.display_name)}…\n"
        else:
            output = f"Error: {self.message}\nPress any key to quit.\n"
        body.update(output)

    @staticmethod
    def _event_line(event: CalendarEvent, selected: bool) -> str:
        prefix = "> " if selected else "  "
        if event.start.date_time is None or event.end.date_time is None:
            return f"{prefix}{event.summary}"
        start = parse_event_datetime(event.start.date_time)
        end = parse_event_datetime(event.end.date_time)
        return f"{prefix}{start:%Y-%m-%d %a} {start:%H:%M}-{end:%H:%M}  {event.summary}"
