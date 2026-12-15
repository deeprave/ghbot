"""Tests for the application shell and global Click configuration."""

from unittest.mock import AsyncMock, MagicMock, patch

import click
import pytest
from click.testing import CliRunner

from ghbot.processor import InfoRepoProcessor


def _capture_info_config(
    args: list[str], *, input: str | bytes | None = None
) -> tuple[object, dict]:
    captured: dict = {}

    async def run_processor(cfg, processor_cls):
        captured.update(cfg)
        return []

    with (
        patch("ghbot.modes.info.run_processor", side_effect=run_processor),
        patch("ghbot.__main__.configure"),
    ):
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, [*args, "info"], input=input)

    return result, captured


def test_no_subcommand_exits_nonzero():
    from ghbot.__main__ import cli

    assert CliRunner().invoke(cli, []).exit_code != 0


def test_root_help_lists_only_scan_commands_with_consistent_descriptions():
    from ghbot.__main__ import cli

    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert "Schema retrieval:" in result.output
    assert "ghbot --schema REPORT" in result.output
    assert "ghbot --schema --id TEXT" in result.output
    assert "ghbot --schema --list" in result.output
    assert "\n  schema" not in result.output
    for description in (
        "Scan for every reportable mode.",
        "Scan for repository summary statistics.",
        "Scan for commits since the latest stable release.",
        "Scan for open issues and pull requests.",
        "Scan for open security alerts.",
        "Scan for repository settings.",
        "Scan for GitHub releases.",
    ):
        assert description in result.output


def test_package_mode_imports_remain_modules():
    from ghbot.modes import drift, issues, release, security, settings

    assert drift.MODE.name == "drift"
    assert issues.MODE.name == "issues"
    assert security.MODE.name == "security"
    assert settings.MODE.name == "settings"
    assert release.MODE.name == "release"


def test_info_subcommand_runs_the_info_processor():
    with (
        patch(
            "ghbot.modes.info.run_processor", new=AsyncMock(return_value=[])
        ) as run_processor,
        patch("ghbot.__main__.configure"),
    ):
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["info"])

    assert result.exit_code == 0
    assert run_processor.call_args.args[1] is InfoRepoProcessor


def test_mode_specific_options_are_not_global():
    with patch("ghbot.modes.info.run_processor", new=AsyncMock()) as run_processor:
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["--json", "info"])

    assert result.exit_code != 0
    assert "No such option" in result.output
    assert "--json" in result.output
    run_processor.assert_not_awaited()


def test_owner_global_option_applies_before_security_mode():
    with (
        patch("ghbot.modes.security.run_mode", new=AsyncMock()) as run_mode,
        patch("ghbot.modes.security.write_report"),
        patch("ghbot.__main__.configure"),
    ):
        run_mode.return_value = MagicMock(render=MagicMock(return_value="report\n"))
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["--owner", "acme", "security"])

    assert result.exit_code == 0
    assert run_mode.await_args.args[0]["owners"] == ["acme"]


def test_env_flag_applies_before_drift_mode():
    with (
        patch("ghbot.modes.drift.run_mode", new=AsyncMock()) as run_mode,
        patch("ghbot.modes.drift.write_report"),
        patch("ghbot.__main__.configure"),
    ):
        run_mode.return_value = MagicMock(render=MagicMock(return_value="report\n"))
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["--env", "drift"])

    assert result.exit_code == 0
    assert run_mode.await_args.args[0]["env"] is True


@pytest.mark.parametrize("command", ["release", "combo"])
def test_global_verbose_reaches_release_reporting(command):
    target = (
        "ghbot.modes.release.run_mode"
        if command == "release"
        else "ghbot.combo.run_combo"
    )
    with (
        patch(target, new=AsyncMock()) as run,
        patch("ghbot.__main__.configure"),
    ):
        run.return_value = MagicMock(
            render=MagicMock(return_value="report\n"), exit_code=0
        )
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["--verbose", command])

    assert result.exit_code == 0
    options = run.await_args.args[2]
    assert (options if command == "release" else options["release"])["verbose"] is True


def test_rate_limit_options_apply_before_info_mode():
    result, captured = _capture_info_config(
        ["--max-rate-wait", "45", "--max-rate-limit-hits", "2"]
    )

    assert result.exit_code == 0
    assert captured["max-rate-wait"] == 45
    assert captured["max-rate-limit-hits"] == 2


@pytest.mark.parametrize("value", ["-1", "1.5", "true", '"three"'])
def test_invalid_toml_rate_wait_is_a_usage_error(tmp_path, value):
    config = tmp_path / "ghbot.toml"
    config.write_text(f"max-rate-wait = {value}\n")
    from ghbot.__main__ import cli

    result = CliRunner().invoke(cli, ["--config", str(config), "info"])

    assert result.exit_code != 0
    assert "max-rate-wait must be a non-negative integer" in result.output


@pytest.mark.parametrize("command", ["security", "issues", "drift"])
def test_registered_modes_accept_global_quiet(command):
    with patch("ghbot.__main__.configure") as configure:
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["--quiet", command, "--help"])

    assert result.exit_code == 0
    assert configure.call_args.kwargs["console_level"] == "warn"


def test_config_file_owners_apply_to_info(tmp_path):
    config = tmp_path / "ghbot.toml"
    config.write_text('owners = "config-owner"\n')
    captured: dict = {}

    async def run_processor(cfg, processor_cls):
        captured.update(cfg)
        return []

    with (
        patch("ghbot.modes.info.run_processor", side_effect=run_processor),
        patch("ghbot.__main__.configure"),
    ):
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["--config", str(config), "info"])

    assert result.exit_code == 0
    assert captured["owners"] == ["config-owner"]


def test_no_env_overrides_configured_environment_token(tmp_path):
    config = tmp_path / "ghbot.toml"
    config.write_text("env = true\n")
    captured: dict = {}

    async def run_processor(cfg, processor_cls):
        captured.update(cfg)
        return []

    with (
        patch("ghbot.modes.info.run_processor", side_effect=run_processor),
        patch("ghbot.__main__.configure"),
    ):
        from ghbot.__main__ import cli

        result = CliRunner().invoke(cli, ["--config", str(config), "--no-env", "info"])

    assert result.exit_code == 0
    assert captured["env"] is False


def test_repo_options_expand_bare_entries_and_preserve_qualified_entries():
    result, captured = _capture_info_config(
        ["--owner", "alice,bob", "--repo", "widget,acme/tools", "--repo", "api"]
    )

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (
        ("alice", "widget"),
        ("bob", "widget"),
        ("acme", "tools"),
        ("alice", "api"),
        ("bob", "api"),
    )


def test_qualified_repo_option_needs_no_owner():
    result, captured = _capture_info_config(["--repo", "acme/widgets"])

    assert result.exit_code == 0
    assert captured["owners"] == []
    assert captured["explicit_repositories"] == (("acme", "widgets"),)


def test_repo_option_uses_owners_from_config_file(tmp_path):
    config = tmp_path / "ghbot.toml"
    config.write_text('owners = "alice,bob"\n')

    result, captured = _capture_info_config(
        ["--config", str(config), "--repo", "widgets"]
    )

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (
        ("alice", "widgets"),
        ("bob", "widgets"),
    )


def test_repo_option_strips_whitespace_from_cli_owners():
    result, captured = _capture_info_config(
        ["--owner", "alice, bob", "--repo", "widgets"]
    )

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (
        ("alice", "widgets"),
        ("bob", "widgets"),
    )


def test_repo_option_strips_whitespace_from_config_owners(tmp_path):
    config = tmp_path / "ghbot.toml"
    config.write_text('owners = "alice, bob"\n')

    result, captured = _capture_info_config(
        ["--config", str(config), "--repo", "widgets"]
    )

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (
        ("alice", "widgets"),
        ("bob", "widgets"),
    )


def test_duplicate_cli_owners_are_deduplicated_before_repository_expansion(caplog):
    with caplog.at_level("WARNING"):
        result, captured = _capture_info_config(
            ["--owner", "Alice,bob", "--owner", "alice,BOB", "--repo", "widgets"]
        )

    assert result.exit_code == 0
    assert captured["owners"] == ["Alice", "bob"]
    assert captured["explicit_repositories"] == (
        ("Alice", "widgets"),
        ("bob", "widgets"),
    )
    assert (
        sum("Duplicate owner skipped" in record.message for record in caplog.records)
        == 2
    )


def test_duplicate_config_owners_are_deduplicated_before_repository_expansion(
    tmp_path, caplog
):
    config = tmp_path / "ghbot.toml"
    config.write_text('owners = "Alice,bob,ALICE"\n')

    with caplog.at_level("WARNING"):
        result, captured = _capture_info_config(
            ["--config", str(config), "--repo", "widgets"]
        )

    assert result.exit_code == 0
    assert captured["owners"] == ["Alice", "bob"]
    assert captured["explicit_repositories"] == (
        ("Alice", "widgets"),
        ("bob", "widgets"),
    )
    assert any("Duplicate owner skipped" in record.message for record in caplog.records)


def test_bare_repo_option_without_owners_is_a_usage_error():
    result, _ = _capture_info_config(["--repo", "widgets"])

    assert result.exit_code != 0
    assert "owner" in result.output.lower()
    assert "widgets" in result.output


def test_repo_sources_expand_in_occurrence_order_and_parse_comments_and_commas(
    tmp_path,
):
    repositories = tmp_path / "repositories.txt"
    repositories.write_text("\n  # ignored\nfile-one, acme/file-two\nfile-three\n")

    result, captured = _capture_info_config(
        [
            "--owner",
            "owner",
            "--repo",
            "inline",
            "--repo",
            f"@{repositories}",
            "--repo",
            "last",
        ]
    )

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (
        ("owner", "inline"),
        ("owner", "file-one"),
        ("acme", "file-two"),
        ("owner", "file-three"),
        ("owner", "last"),
    )


def test_comment_only_repo_file_is_a_usage_error(tmp_path):
    repositories = tmp_path / "repositories.txt"
    repositories.write_text("\n  # no repositories\n\n")

    result, captured = _capture_info_config(
        ["--owner", "owner", "--repo", f"@{repositories}"]
    )

    assert result.exit_code != 0
    assert not captured


@pytest.mark.parametrize(
    "entry", ["owner/", "/repository", "one/two/three", "owner/invalid@repo"]
)
def test_malformed_repo_option_is_a_usage_error(entry):
    result, _ = _capture_info_config(["--repo", entry])

    assert result.exit_code != 0
    assert entry in result.output


def test_unreadable_repo_file_is_a_usage_error(tmp_path):
    missing = tmp_path / "missing-repositories.txt"

    result, _ = _capture_info_config(["--repo", f"@{missing}"])

    assert result.exit_code != 0
    assert str(missing) in result.output


def test_invalid_utf8_repo_file_is_a_usage_error(tmp_path):
    repositories = tmp_path / "repositories.txt"
    repositories.write_bytes(b"\xff")

    result, _ = _capture_info_config(["--repo", f"@{repositories}"])

    assert result.exit_code != 0
    assert str(repositories) in result.output


def test_repo_file_strips_utf8_bom_from_first_entry(tmp_path):
    repositories = tmp_path / "repositories.txt"
    repositories.write_bytes(b"\xef\xbb\xbfacme/widgets\n")

    result, captured = _capture_info_config(["--repo", f"@{repositories}"])

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (("acme", "widgets"),)


def test_repo_option_accepts_multiple_files(tmp_path):
    first = tmp_path / "first.txt"
    first.write_text("acme/one\n")
    second = tmp_path / "second.txt"
    second.write_text("acme/two\n")

    result, captured = _capture_info_config(
        ["--repo", f"@{first}", "--repo", f"@{second}"]
    )

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (("acme", "one"), ("acme", "two"))


def test_repo_stdin_is_expanded_in_order_with_deduplication(caplog):
    with caplog.at_level("WARNING"):
        result, captured = _capture_info_config(
            ["--owner", "Acme", "--repo", "first", "--repo", "@-", "--repo", "last"],
            input=" # ignored\nsecond,acme/FIRST\n",
        )
    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (
        ("Acme", "first"),
        ("Acme", "second"),
        ("Acme", "last"),
    )
    assert any("duplicate" in record.message.lower() for record in caplog.records)

    result, captured = _capture_info_config(
        ["--owner", "Acme", "--repo", "@-", "--repo", "@-"], input="acme/one\n"
    )
    assert result.exit_code != 0
    assert "only once" in result.output
    assert not captured


@pytest.mark.parametrize("entry", ["@", "@-"])
def test_empty_repo_source_is_a_usage_error_before_processing(entry):
    result, captured = _capture_info_config(["--repo", entry], input="")
    assert result.exit_code != 0
    assert not captured


def test_invalid_utf8_stdin_is_a_usage_error_before_processing():
    result, captured = _capture_info_config(["--repo", "@-"], input=b"\xff")
    assert result.exit_code != 0
    assert "repository list" in result.output
    assert not captured


def test_unavailable_stdin_is_a_usage_error():
    from ghbot.__main__ import _repository_source_entries

    stream = MagicMock()
    stream.buffer.read.side_effect = OSError("unavailable")
    with (
        patch("ghbot.__main__.sys.stdin", stream),
        pytest.raises(click.UsageError, match="repository list"),
    ):
        _repository_source_entries("@-")


def test_repo_candidates_are_case_insensitively_deduplicated(caplog):
    with caplog.at_level("WARNING"):
        result, captured = _capture_info_config(
            ["--owner", "Acme", "--repo", "widgets,acme/WIDGETS"]
        )

    assert result.exit_code == 0
    assert captured["explicit_repositories"] == (("Acme", "widgets"),)
    assert any("duplicate" in record.message.lower() for record in caplog.records)
