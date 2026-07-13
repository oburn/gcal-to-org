"""Typed Calendar API and domain models."""

from pydantic import BaseModel, ConfigDict, Field


def _google_alias(field_name: str) -> str:
    if field_name == "self_":
        return "self"
    first, *rest = field_name.split("_")
    return first + "".join(part.title() for part in rest)


class ApiModel(BaseModel):
    """Base model for the subset of Google API data used by the application."""

    model_config = ConfigDict(
        alias_generator=_google_alias,
        extra="ignore",
        populate_by_name=True,
        strict=True,
    )


class Attendee(ApiModel):
    """A Calendar event attendee."""

    email: str = ""
    display_name: str = ""
    resource: bool = False
    response_status: str = ""
    self_: bool = False
    optional: bool = False


class EventTime(ApiModel):
    """Timed or all-day Calendar event boundary."""

    date_time: str | None = None
    date: str | None = None


class CalendarEvent(ApiModel):
    """Calendar event fields required by this application."""

    id: str = ""
    etag: str = ""
    status: str = ""
    html_link: str = ""
    summary: str = ""
    start: EventTime = Field(default_factory=EventTime)
    end: EventTime = Field(default_factory=EventTime)
    attendees: tuple[Attendee, ...] = Field(default=(), strict=False)


class RoomResource(BaseModel):
    """A Google Calendar room resource."""

    model_config = ConfigDict(frozen=True, strict=True)

    email: str
    display_name: str


class BusyPeriod(ApiModel):
    """A busy interval returned by free/busy."""

    start: str
    end: str


class FreeBusyCalendar(ApiModel):
    """Free/busy information for one calendar resource."""

    busy: tuple[BusyPeriod, ...] = Field(default=(), strict=False)


class FreeBusyResponse(ApiModel):
    """Typed free/busy API response."""

    calendars: dict[str, FreeBusyCalendar] = Field(default_factory=dict)
