"""Opt-in read-only Google Calendar integration checks."""

import os
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from gcal_to_org.google_calendar import GoogleCalendarGateway


@pytest.mark.integration
@pytest.mark.skipif(
    os.environ.get("RUN_GOOGLE_INTEGRATION") != "1", reason="explicit opt-in required"
)
def test_list_primary_calendar_events() -> None:
    """Authenticate and perform a read-only paginated event request."""
    now = datetime.now().astimezone()
    gateway = GoogleCalendarGateway(
        Path(".integration-store"),
        Path.home() / "MyDrive/Config/gcal-to-org/client_secret.json",
    )
    events = gateway.list_events(now, now + timedelta(days=1), order_by_start=True)
    assert isinstance(events, tuple)
