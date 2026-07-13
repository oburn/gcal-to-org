# gcal-to-org

`gcal-to-org` is a macOS command-line application that reads a user's primary
Google Calendar. It can generate an Org mode file or interactively find and
book available Sydney meeting rooms.

The application requires Python 3.14.6 or later and is managed with
[uv](https://docs.astral.sh/uv/).

## Setup

Install `uv` and the `task` command runner, then download a Google OAuth desktop
client configuration. By default, the application reads it from:

```text
$HOME/MyDrive/Config/gcal-to-org/client_secret.json
```

Use the global `--clientSecret` option before the subcommand to select another
file.

The first Calendar command opens a browser for authorization. Tokens are stored
under `$HOME/.local/share/gcal-to-org` by default. Use the global `--store`
option before the subcommand to select an isolated token directory.

## Install as a local tool

From the repository, install the current version into uv's machine-local tool
environment:

```bash
task install
```

The task runs the following command, which can also be used directly:

```bash
uv tool install --force --reinstall-package gcal-to-org \
  --python "$(cat .python-version)" .
```

This builds a non-editable snapshot of the current checkout and installs its
dependencies in an isolated environment managed by uv. It does not upload or
publish the package. The task reads the Python version from `.python-version`
and passes it to uv, so changing that file also changes the interpreter used by
the next installation. The `--force` option replaces the existing tool, while
`--reinstall-package gcal-to-org` refreshes and rebuilds the project instead of
reusing a cached build with the same version number. Run `task install` again
after checking out a release or making source changes; third-party dependencies
can still come from uv's cache.

uv places the `gcal-to-org` executable in its tool binary directory. If the
command is not on `PATH`, run this once and then restart the shell:

```bash
uv tool update-shell
```

Use `uv tool dir` to locate the isolated tool environment or `uv tool dir --bin`
to locate the installed executable.

The OAuth client file and cached tokens are not included in the installed
package. At runtime the tool still reads the client file from
`$HOME/MyDrive/Config/gcal-to-org/client_secret.json` and stores tokens under
`$HOME/.local/share/gcal-to-org` unless their global options override those
locations.

## Usage from any directory

Once installed, call `gcal-to-org` directly; neither the repository nor
`uv run` needs to be the current directory. For example:

```bash
cd "$HOME/Documents/org"
gcal-to-org generate calendar.org
```

Here, the relative output path creates `calendar.org` in
`$HOME/Documents/org`. Find and book a room from any directory in the same way:

```bash
gcal-to-org room
```

Global options must appear before the subcommand. When overriding a credential
or token location from another directory, prefer an absolute path:

```bash
gcal-to-org \
  --clientSecret "$HOME/MyDrive/Config/gcal-to-org/client_secret.json" \
  --store "$HOME/.local/share/gcal-to-org" \
  generate calendar.org
```

Control the time window with `--backDays` and `--forwardDays` after the
subcommand:

```bash
gcal-to-org generate calendar.org --backDays 30 --forwardDays 60
```

The room interface supports `j`/`k` or arrow keys, Enter to select or book,
Escape to return, and `q` or Ctrl-C to quit. Booking updates the event without
sending attendee notifications.

## Run from the repository

During development, synchronize the locked environment and run the checkout
without installing it:

```bash
uv sync --all-groups
```

Generate an Org file directly from the checkout:

```bash
uv run gcal-to-org generate /tmp/calendar.org
```

Override the OAuth client file when needed:

```bash
uv run gcal-to-org --clientSecret ./client_secret.json generate /tmp/calendar.org
```

Find upcoming meetings without rooms and book an available room:

```bash
uv run gcal-to-org room
```

## Development

The Taskfile provides the local workflow:

```bash
task sync
task check
task run -- generate /tmp/calendar.org
task build
task install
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
