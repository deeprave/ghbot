from unittest.mock import AsyncMock, MagicMock, patch

from click.testing import CliRunner
from jsonschema import Draft202012Validator

from ghbot.modes import combinable_modes, discover_modes
from ghbot.modes.release import MODE, ReleaseCollectionReport, release
from ghbot.processor import RepoResult
from ghbot.schemas import current_schema, schema_entries


def test_release_mode_is_discovered_and_combinable():
    assert MODE.name == "release"
    assert MODE.combine_key == "050"
    assert isinstance(MODE.new_collection({}), ReleaseCollectionReport)
    assert "release" in {mode.name for mode in discover_modes()}
    assert "release" in {mode.name for mode in combinable_modes()}


def test_release_command_routes_every_output_format_and_output_file(tmp_path):
    collection = MagicMock(render=MagicMock(return_value="report\n"))
    destination = tmp_path / "releases.json"
    with (
        patch(
            "ghbot.modes.release.run_mode", new=AsyncMock(return_value=collection)
        ) as run_mode,
        patch("ghbot.modes.release.write_report") as write_report,
    ):
        plain = CliRunner().invoke(release, [], obj={"cfg": {}})
        table = CliRunner().invoke(release, ["--table"], obj={"cfg": {}})
        json_result = CliRunner().invoke(
            release, ["--json", "--output", str(destination)], obj={"cfg": {}}
        )

    assert plain.exit_code == table.exit_code == json_result.exit_code == 0
    assert [call.args[2] for call in run_mode.await_args_list] == [
        {"format": "plain", "verbose": False, "prerelease": False, "limit": None},
        {"format": "table", "verbose": False, "prerelease": False, "limit": None},
        {"format": "json", "verbose": False, "prerelease": False, "limit": None},
    ]
    assert write_report.call_args_list[-1].args == ("report\n", destination)


def test_release_command_passes_verbose_to_collection():
    collection = MagicMock(render=MagicMock(return_value="report\n"))
    with (
        patch(
            "ghbot.modes.release.run_mode", new=AsyncMock(return_value=collection)
        ) as run_mode,
        patch("ghbot.modes.release.write_report"),
    ):
        result = CliRunner().invoke(release, [], obj={"cfg": {"verbose": True}})
    assert result.exit_code == 0
    assert MODE.new_collection(run_mode.await_args.args[2]).verbose is True


def test_release_options_and_validation():
    collection = MagicMock(render=MagicMock(return_value="report\n"))
    with (
        patch(
            "ghbot.modes.release.run_mode", new=AsyncMock(return_value=collection)
        ) as run_mode,
        patch("ghbot.modes.release.write_report"),
    ):
        result = CliRunner().invoke(
            release, ["--prerelease", "--limit", "2"], obj={"cfg": {}}
        )
        assert result.exit_code == 0
        assert run_mode.await_args.args[2]["prerelease"] is True
        assert run_mode.await_args.args[2]["limit"] == 2
        assert (
            CliRunner().invoke(release, ["--limit", "0"], obj={"cfg": {}}).exit_code
            != 0
        )
        assert (
            CliRunner()
            .invoke(release, ["--last", "--limit", "2"], obj={"cfg": {}})
            .exit_code
            != 0
        )


def test_release_schema_is_current_and_validates_collection_output():
    schema_id = "ghbot://schemas/release/1.0.json"

    assert ("release", schema_id) in schema_entries()
    assert current_schema("release")["$id"] == schema_id
    report = ReleaseCollectionReport(
        [
            RepoResult(
                "acme",
                "api",
                results={
                    "releases": [
                        {
                            "tag_name": "v1.0.0",
                            "name": None,
                            "created_at": "2026-12-01T00:00:00Z",
                            "published_at": None,
                            "draft": True,
                            "prerelease": False,
                            "author": {"login": None},
                        }
                    ]
                },
            )
        ]
    )
    Draft202012Validator(current_schema("release")).validate(report.document())
