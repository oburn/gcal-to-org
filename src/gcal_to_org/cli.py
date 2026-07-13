"""Typer command-line interface."""

import os
from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer

from gcal_to_org.generate import DEFAULT_BACK_DAYS, DEFAULT_FORWARD_DAYS, generate_org
from gcal_to_org.google_calendar import GoogleCalendarGateway, validate_client_secret
from gcal_to_org.rooms import DEFAULT_ROOM_BACK_DAYS, DEFAULT_ROOM_FORWARD_DAYS
from gcal_to_org.tui import RoomApp

DEFAULT_STORE = "$HOME/.local/share/gcal-to-org"
DEFAULT_CLIENT_SECRET = "$HOME/MyDrive/Config/gcal-to-org/client_secret.json"

app = typer.Typer(
    name="gcal-to-org",
    help="Google Calendar tools",
    add_completion=False,
    no_args_is_help=True,
    pretty_exceptions_enable=False,
)
_store_path = Path(os.path.expandvars(DEFAULT_STORE))
_client_secret_path = Path(os.path.expandvars(DEFAULT_CLIENT_SECRET))


@app.callback()
def configure(
    store: Annotated[
        str,
        typer.Option("--store", help="Directory to store OAuth tokens"),
    ] = DEFAULT_STORE,
    client_secret: Annotated[
        str,
        typer.Option("--clientSecret", help="Path to the Google OAuth client secrets JSON file"),
    ] = DEFAULT_CLIENT_SECRET,
) -> None:
    """Configure shared command options."""
    global _client_secret_path, _store_path
    _store_path = Path(os.path.expandvars(store)).expanduser()
    _client_secret_path = Path(os.path.expandvars(client_secret)).expanduser()


@app.command()
def generate(
    output_file: Annotated[Path, typer.Argument(metavar="FILE")],
    back_days: Annotated[
        int,
        typer.Option("--backDays", min=0, help="How many days back to process events"),
    ] = DEFAULT_BACK_DAYS,
    forward_days: Annotated[
        int,
        typer.Option("--forwardDays", min=0, help="How many days forward to process events"),
    ] = DEFAULT_FORWARD_DAYS,
) -> None:
    """Generate an Org file from Google Calendar."""
    try:
        validate_client_secret(_client_secret_path)
        gateway = GoogleCalendarGateway(_store_path, _client_secret_path)
        generate_org(
            gateway,
            output_file,
            datetime.now().astimezone(),
            back_days,
            forward_days,
        )
    except Exception as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=1) from error


@app.command()
def room(
    forward_days: Annotated[
        int,
        typer.Option(
            "--forwardDays", min=0, help="How many days forward to look for events without rooms"
        ),
    ] = DEFAULT_ROOM_FORWARD_DAYS,
    back_days: Annotated[
        int,
        typer.Option("--backDays", min=0, help="How many days back to mine known rooms"),
    ] = DEFAULT_ROOM_BACK_DAYS,
) -> None:
    """Find upcoming events without rooms and suggest rooms on L28/L30."""
    try:
        validate_client_secret(_client_secret_path)
        gateway = GoogleCalendarGateway(_store_path, _client_secret_path)
        application = RoomApp(
            gateway,
            datetime.now().astimezone(),
            back_days,
            forward_days,
        )
        application.run()
    except Exception as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(code=1) from error


def main() -> None:
    """Run the command-line application."""
    app()
