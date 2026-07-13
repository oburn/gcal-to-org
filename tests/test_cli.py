"""Tests for the compatible Typer command surface."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from gcal_to_org.cli import app


def test_root_help_lists_commands_without_completion_options() -> None:
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "generate" in result.stdout
    assert "room" in result.stdout
    assert "--clientSecret" in result.stdout
    assert "install-completion" not in result.stdout


def test_generate_help_preserves_camel_case_flags() -> None:
    result = CliRunner().invoke(app, ["generate", "--help"])
    assert result.exit_code == 0
    assert "--backDays" in result.stdout
    assert "--forwardDays" in result.stdout


def test_client_secret_option_selects_oauth_file(tmp_path: Path) -> None:
    client_secret = tmp_path / "oauth.json"
    result = CliRunner().invoke(
        app,
        ["--clientSecret", str(client_secret), "generate", str(tmp_path / "calendar.org")],
    )
    assert result.exit_code == 1
    assert f"OAuth client secrets file not found: {client_secret}" in result.output


def test_client_secret_defaults_below_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    expected = tmp_path / "MyDrive/Config/gcal-to-org/client_secret.json"
    result = CliRunner().invoke(app, ["generate", str(tmp_path / "calendar.org")])
    assert result.exit_code == 1
    assert f"OAuth client secrets file not found: {expected}" in result.output
