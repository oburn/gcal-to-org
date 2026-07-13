# gcal-to-org

`gcal-to-org` is a macOS command-line application that reads a user's primary
Google Calendar. It can generate an Org mode file or interactively find and
book available Sydney meeting rooms.

The application requires Python 3.14.6 or later and is managed with
[uv](https://docs.astral.sh/uv/).

## Setup

Install `uv`, then download a Google OAuth desktop client configuration. By
default, the application reads it from:

```text
$HOME/MyDrive/Config/gcal-to-org/client_secret.json
```

Use the global `--clientSecret` option before the subcommand to select another
file.

Synchronize the locked environment:

```bash
uv sync --all-groups
```

The first Calendar command opens a browser for authorization. Tokens are stored
under `$HOME/.local/share/gcal-to-org` by default. Use the global `--store`
option before the subcommand to select an isolated token directory.

## Usage

Generate an Org file:

```bash
uv run gcal-to-org generate /tmp/calendar.org
```

Override the OAuth client file when needed:

```bash
uv run gcal-to-org --clientSecret ./client_secret.json generate /tmp/calendar.org
```

Control the time window with `--backDays` and `--forwardDays`:

```bash
uv run gcal-to-org generate /tmp/calendar.org --backDays 30 --forwardDays 60
```

Find upcoming meetings without rooms and book an available room:

```bash
uv run gcal-to-org room
```

The room interface supports `j`/`k` or arrow keys, Enter to select or book,
Escape to return, and `q` or Ctrl-C to quit. Booking updates the event without
sending attendee notifications.

## Development

The Taskfile provides the local workflow:

```bash
task sync
task check
task run -- generate /tmp/calendar.org
task build
```

`task check` verifies the lockfile, formatting, Ruff linting, strict Pyright
typing, pytest with at least 50% branch coverage, and the wheel/source build.
`Any` is allowed only in `google_calendar.py`, which isolates the dynamically
typed Google SDK.

Run the opt-in, read-only Google integration checks manually:

```bash
task integration-test
```

They use `.integration-store` for tokens and never patch events or book rooms.

## License

Licensed under the [Apache License 2.0](LICENSE).
