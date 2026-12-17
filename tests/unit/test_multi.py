from unittest.mock import AsyncMock, MagicMock, patch

import click
import pytest
from click.testing import CliRunner

from ghbot.__main__ import cli
from ghbot.report_style import CombinedCollectionReport, ReportSection


def test_multi_routes_options_and_order_with_settings_table_fallback():
    report = MagicMock(exit_code=0, render=MagicMock(return_value="report\n"))
    with patch("ghbot.multi.run_combo", new=AsyncMock(return_value=report)) as run:
        result = CliRunner().invoke(
            cli,
            ["activity", "settings", "release", "--table", "--depth", "7", "--last"],
        )
    assert result.exit_code == 0, result.output
    _, modes, options = run.await_args.args
    assert [mode.name for mode in modes] == ["activity", "settings", "release"]
    assert options["activity"]["depth"] == 7
    assert options["settings"]["format"] == "plain"
    assert options["release"]["limit"] == 1
    assert "depth" not in options["settings"]


def test_multi_list_and_stdin_conflict(tmp_path):
    reports = tmp_path / "reports.txt"
    reports.write_text("settings release")
    report = MagicMock(exit_code=0, render=MagicMock(return_value="report\n"))
    with patch("ghbot.multi.run_combo", new=AsyncMock(return_value=report)) as run:
        result = CliRunner().invoke(cli, ["activity", f"@{reports}", "--json"])
        assert result.exit_code == 0, result.output
        assert [mode.name for mode in run.await_args.args[1]] == [
            "activity",
            "settings",
            "release",
        ]
        result = CliRunner().invoke(
            cli, ["--repo", "@-", "activity", "@-"], input="anything"
        )
        assert result.exit_code != 0
        assert "standard input" in result.output

    with (
        patch("ghbot.multi.sys.stdin") as stdin,
        patch("ghbot.__main__.resolve_selection") as resolve,
        patch("ghbot.__main__._repository_source_entries") as repository_source,
    ):
        from ghbot.__main__ import SchemaDispatchGroup

        context = cli.make_context("ghbot", [], resilient_parsing=True)
        group = SchemaDispatchGroup(
            name="ghbot", params=cli.params, commands=cli.commands
        )
        with pytest.raises(click.UsageError, match="standard input"):
            group.parse_args(context, ["--repo", "@-", "activity", "@-"])
        stdin.buffer.read.assert_not_called()
        resolve.assert_not_called()
        repository_source.assert_not_called()


def test_multi_rejects_unused_options_and_nonreportable_modes():
    with patch("ghbot.multi.run_combo", new=AsyncMock()) as run:
        for args in (["settings", "release", "--depth", "2"], ["activity", "info"]):
            result = CliRunner().invoke(cli, args)
            assert result.exit_code != 0
        assert "cannot be included" in result.output
        run.assert_not_awaited()


def test_multi_help_lists_selected_report_options_without_scanning():
    with patch("ghbot.multi.run_combo", new=AsyncMock()) as run:
        result = CliRunner().invoke(cli, ["activity", "release", "--help"])
        assert result.exit_code == 0
        assert "--depth" in result.output
        assert "--prerelease" in result.output
        run.assert_not_awaited()
    report = MagicMock(exit_code=0, render=MagicMock(return_value="report\n"))
    with (
        patch("ghbot.multi.run_combo", new=AsyncMock(return_value=report)),
        patch("ghbot.multi.write_report") as write_report,
    ):
        result = CliRunner().invoke(cli, ["activity", "release", "--output", "--help"])
        assert result.exit_code == 0
        assert str(write_report.call_args.args[1]) == "--help"


def test_mixed_format_sections():
    first = MagicMock(render=MagicMock(return_value="table"))
    second = MagicMock(render=MagicMock(return_value="plain"))
    combined = CombinedCollectionReport(
        (ReportSection("activity", first), ReportSection("settings", second, True))
    )
    assert "table" in combined.render("table")
    first.render.assert_called_once_with("table")
    second.render.assert_called_once_with("plain")
