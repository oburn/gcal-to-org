# AGENTS.md

## Project Overview

- `gcal-to-org` requires Python 3.14.6 or later and is a macOS CLI that reads the user's primary Google
  Calendar and writes Org mode output.
- `generate` creates an Org file. `room` finds upcoming meetings without rooms
  and interactively books available Sydney rooms.
- Active code lives under `src/gcal_to_org/`. Root Go files and `go.mod` are a
  frozen reference implementation; do not update them in lockstep with Python.
- The project is repository-local and is always run with `uv` from the root.

## Common Commands

- `task check` - lock, format, lint, strict-type, test/coverage, and build checks.
- `uv run pytest` - run unit and interaction tests with 50% branch coverage.
- `uv run pyright` - run strict type checking across source and tests.
- `uv run ruff check src tests` - lint.
- `uv run ruff format --check src tests` - check formatting.
- `task run -- generate /tmp/calendar.org` - run the active CLI.
- `task integration-test` - opt-in read-only live Google checks.

## Credentials and Local State

- OAuth client configuration is `client_secret.json` in the repository root.
- Never commit client secrets, tokens, generated calendars, or `.integration-store`.
- `--store` changes OAuth token storage; use a temporary directory when testing.
- Live commands open a browser and may require interactive authorization.

## Coding Notes

- Use a `src/gcal_to_org/` package and keep business logic separate from Google
  API and Textual presentation code.
- All code and tests must be fully typed and pass strict Pyright.
- `Any` is prohibited except where required inside `google_calendar.py`, the sole
  dynamic Google SDK boundary. Ask the user before allowing it anywhere else.
- Google responses must be validated into Pydantic models before leaving that boundary.
- Preserve Typer command names, camel-case flags, Org formatting, warning rules,
  and Textual key behavior unless explicitly asked to change them.
- Room filtering is Sydney-specific (`SYD 363 George St`, levels 28/30).

## Validation

- Always run `task check` after Python changes.
- Unit tests must not require Google credentials or live Calendar access.
- Live integration tests must remain read-only; never book a real room in tests.
- If dependencies change, update and commit `uv.lock` intentionally.
