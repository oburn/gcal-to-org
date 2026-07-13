"""Tests for conversion at the dynamic Google JSON boundary."""

from gcal_to_org.models import CalendarEvent, FreeBusyResponse


def test_google_json_arrays_convert_to_typed_tuples() -> None:
    event = CalendarEvent.model_validate(
        {
            "id": "event-1",
            "start": {"dateTime": "2026-07-14T09:00:00+10:00"},
            "end": {"dateTime": "2026-07-14T09:30:00+10:00"},
            "attendees": [{"email": "me@example.com", "self": True}],
        }
    )
    free_busy = FreeBusyResponse.model_validate(
        {
            "calendars": {
                "room@example.com": {
                    "busy": [
                        {
                            "start": "2026-07-14T09:00:00+10:00",
                            "end": "2026-07-14T09:30:00+10:00",
                        }
                    ]
                }
            }
        }
    )

    assert event.attendees[0].self_
    assert free_busy.calendars["room@example.com"].busy[0].start.endswith("+10:00")
