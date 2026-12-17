from collections.abc import AsyncIterator

import pytest

from ghbot.errors import (
    FatalError,
    GitHubForbiddenError,
    GitHubPrimaryRateLimitError,
    GitHubSecondaryRateLimitError,
)
from ghbot.modes.release import ReleaseRepoProcessor


class Monitor:
    def __init__(self) -> None:
        self.events = []

    async def send_event(self, event) -> None:
        self.events.append(event)


class GitHub:
    def __init__(self, releases: list[dict] | Exception) -> None:
        self.releases = releases
        self.iterations = []

    def getiter(
        self, url: str, *, url_vars=None, iterable_key=None
    ) -> AsyncIterator[dict]:
        self.iterations.append((url, url_vars, iterable_key))

        async def entries():
            if isinstance(self.releases, Exception):
                raise self.releases
            for release in self.releases:
                yield release

        return entries()


@pytest.mark.anyio
async def test_collects_every_release_with_nullable_metadata_and_states():
    gh = GitHub(
        [
            {
                "tag_name": "v2.0.0-rc1",
                "name": None,
                "created_at": "2026-12-12T12:00:00Z",
                "published_at": None,
                "draft": True,
                "prerelease": True,
                "author": None,
            },
            {
                "tag_name": "v1.0.0",
                "name": "First release",
                "created_at": "2026-01-01T00:00:00Z",
                "published_at": "2026-01-02T00:00:00Z",
                "draft": False,
                "prerelease": False,
                "author": {"login": "octocat"},
                "body": "Release notes",
            },
        ]
    )

    result = await ReleaseRepoProcessor(
        "owner",
        "repo",
        gh,
        Monitor(),
        {"verbose": True, "format": "plain", "prerelease": True},
    ).run()

    assert result.status == "success"
    assert result.results["releases"] == [
        {
            "tag_name": "v2.0.0-rc1",
            "name": None,
            "created_at": "2026-12-12T12:00:00Z",
            "published_at": None,
            "draft": True,
            "prerelease": True,
            "author": {"login": None},
        },
        {
            "tag_name": "v1.0.0",
            "name": "First release",
            "created_at": "2026-01-01T00:00:00Z",
            "published_at": "2026-01-02T00:00:00Z",
            "draft": False,
            "prerelease": False,
            "author": {"login": "octocat"},
        },
    ]
    assert gh.iterations == [
        (
            "/repos/{owner}/{repo}/releases",
            {"owner": "owner", "repo": "repo"},
            None,
        )
    ]
    assert result.results["_release_messages"] == [None, "Release notes"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "options,expected",
    [
        ({}, ["v1", "v0"]),
        ({"prerelease": True, "limit": 2}, ["v2-rc", "v1"]),
        ({"limit": 1}, ["v1"]),
    ],
)
async def test_release_selection_filters_before_limiting(options, expected):
    releases = [
        {
            "tag_name": tag,
            "created_at": "2026-01-01T00:00:00Z",
            "draft": False,
            "prerelease": pre,
            "body": tag,
        }
        for tag, pre in [("v2-rc", True), ("v1", False), ("v0", False)]
    ]
    result = await ReleaseRepoProcessor(
        "owner", "repo", GitHub(releases), Monitor(), {**options, "verbose": True}
    ).run()
    assert [item["tag_name"] for item in result.results["releases"]] == expected
    assert result.results["_release_messages"] == expected


@pytest.mark.anyio
@pytest.mark.parametrize(
    "options",
    [
        {},
        {"verbose": True, "format": "json"},
        {"verbose": True, "format": "table"},
        {"verbose": False, "format": "plain"},
    ],
)
async def test_release_messages_are_not_retained_when_not_displayed(options):
    result = await ReleaseRepoProcessor(
        "owner",
        "repo",
        GitHub(
            [
                {
                    "tag_name": "v1",
                    "created_at": "2026-01-01T00:00:00Z",
                    "draft": False,
                    "prerelease": False,
                    "body": "notes",
                }
            ]
        ),
        Monitor(),
        options,
    ).run()
    assert "_release_messages" not in result.results


@pytest.mark.anyio
async def test_empty_release_collection_is_successful_data():
    result = await ReleaseRepoProcessor("owner", "repo", GitHub([]), Monitor()).run()

    assert result.status == "success"
    assert result.results["releases"] == []
    assert result.unavailable == {}


@pytest.mark.anyio
async def test_recoverable_release_failure_is_partial_and_localised():
    result = await ReleaseRepoProcessor(
        "owner", "repo", GitHub(GitHubForbiddenError("denied")), Monitor()
    ).run()

    assert result.status == "partial"
    assert result.results["releases"] is None
    assert result.unavailable["releases"].reason == "forbidden"
    assert result.errors == ["releases: denied"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "error",
    [
        GitHubPrimaryRateLimitError("limited"),
        GitHubSecondaryRateLimitError("limited"),
        FatalError("fatal"),
    ],
)
async def test_fatal_errors_propagate(error):
    with pytest.raises(type(error)) as raised:
        await ReleaseRepoProcessor(
            "owner",
            "repo",
            GitHub(error),
            Monitor(),
        ).run()
    assert raised.value is error


@pytest.mark.anyio
async def test_invalid_release_data_is_a_recoverable_release_failure():
    result = await ReleaseRepoProcessor(
        "owner",
        "repo",
        GitHub([{"tag_name": "v1", "created_at": "2026-01-01T00:00:00Z"}]),
        Monitor(),
    ).run()

    assert result.status == "partial"
    assert result.results["releases"] is None
    assert result.unavailable["releases"].reason == "error"
    assert result.errors and result.errors[0].startswith("releases:")
