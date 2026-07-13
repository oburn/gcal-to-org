"""Tests for the compatible Typer command surface."""

from typer.testing import CliRunner

from gcal_to_org.cli import app


def test_root_help_lists_commands_without_completion_options() -> None:
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "generate" in result.stdout
    assert "room" in result.stdout
    assert "install-completion" not in result.stdout


def test_generate_help_preserves_camel_case_flags() -> None:
    result = CliRunner().invoke(app, ["generate", "--help"])
    assert result.exit_code == 0
    assert "--backDays" in result.stdout
    assert "--forwardDays" in result.stdout
