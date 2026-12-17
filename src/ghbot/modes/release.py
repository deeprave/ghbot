"""GitHub release inventory mode."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import click

from ghbot.errors import (
    FatalError,
    GitHubApiError,
    GitHubPrimaryRateLimitError,
    GitHubSecondaryRateLimitError,
)
from ghbot.github.client import github_api_call
from ghbot.log import get_logger
from ghbot.processor import (
    FeedbackEvent,
    GitHubClient,
    Monitor,
    RepoResult,
    display_metric,
    record_unavailable,
    report_metadata,
    unavailable_reason,
)
from ghbot.report_style import (
    JSONReportStyle,
    PlainReportStyle,
    ReportStyle,
    TableColumn,
    TableReportStyle,
    output_format,
    write_report,
)
from ghbot.runner import run_mode

log = get_logger(__name__)


class ReleaseRepoProcessor:
    """Collect filtered, optionally limited GitHub releases for one repository."""

    def __init__(
        self,
        owner: str,
        repo: str,
        gh: GitHubClient,
        monitor: Monitor,
        options: dict | None = None,
        *,
        owner_type: str | None = None,
    ) -> None:
        if not owner or not repo:
            raise ValueError("owner and repo must be non-empty strings")
        self._owner = owner
        self._repo = repo
        self._gh = gh
        self._monitor = monitor
        self._owner_type = owner_type
        self._include_prerelease = bool(options and options.get("prerelease"))
        self._limit = options.get("limit") if options else None
        self._include_messages = bool(
            options
            and options.get("verbose")
            and options.get("format", "plain") == "plain"
        )

    @property
    def owner(self) -> str:
        return self._owner

    @property
    def repo(self) -> str:
        return self._repo

    @property
    def owner_type(self) -> str | None:
        return self._owner_type

    async def run(self) -> RepoResult:
        result = RepoResult(owner=self._owner, repo=self._repo)
        try:
            await self._fetch_releases(result)
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError, FatalError):
            raise
        except Exception as error:  # noqa: BLE001 - processors return failed results.
            result.status = "failed"
            result.errors.append(str(error))
            await self._monitor.send_event(
                FeedbackEvent("error", "error", f"unexpected release error: {error}")
            )
        else:
            if result.errors:
                result.status = "partial"
        return result

    async def _fetch_releases(self, result: RepoResult) -> None:
        await self._monitor.send_event(
            FeedbackEvent("progress", "debug", "fetching releases")
        )
        try:
            async with github_api_call(self._gh):
                raw_releases = []
                releases = []
                async for item in self._gh.getiter(
                    "/repos/{owner}/{repo}/releases",
                    url_vars={"owner": self._owner, "repo": self._repo},
                ):
                    release = _project_release(item)
                    if release["prerelease"] and not self._include_prerelease:
                        continue
                    raw_releases.append(item)
                    releases.append(release)
                    if self._limit is not None and len(releases) >= self._limit:
                        break
        except (GitHubPrimaryRateLimitError, GitHubSecondaryRateLimitError):
            raise
        except GitHubApiError as error:
            result.results["releases"] = None
            record_unavailable(
                result, "releases", reason=unavailable_reason(error), error=error
            )
            result.errors.append(f"releases: {error}")
            await self._monitor.send_event(
                FeedbackEvent("fetch", "error", f"failed to fetch releases: {error}")
            )
        else:
            result.results["releases"] = releases
            if self._include_messages:
                result.results["_release_messages"] = [
                    item.get("body") if isinstance(item, Mapping) else None
                    for item in raw_releases
                ]


def _project_release(value: object) -> dict[str, object]:
    """Project one GitHub release into the public release-report record."""
    if not isinstance(value, Mapping):
        raise GitHubApiError("release response entry is invalid")

    tag_name = value.get("tag_name")
    created_at = value.get("created_at")
    draft = value.get("draft")
    prerelease = value.get("prerelease")
    if not isinstance(tag_name, str) or not isinstance(created_at, str):
        raise GitHubApiError("release response is missing identity metadata")
    if not isinstance(draft, bool) or not isinstance(prerelease, bool):
        raise GitHubApiError("release response has invalid lifecycle metadata")

    name = value.get("name")
    published_at = value.get("published_at")
    author = value.get("author")
    if name is not None and not isinstance(name, str):
        raise GitHubApiError("release response has an invalid name")
    if published_at is not None and not isinstance(published_at, str):
        raise GitHubApiError("release response has an invalid publication timestamp")
    if author is not None and not isinstance(author, Mapping):
        raise GitHubApiError("release response has an invalid author")
    author_login = author.get("login") if isinstance(author, Mapping) else None
    if author_login is not None and not isinstance(author_login, str):
        raise GitHubApiError("release response has an invalid author login")

    return {
        "tag_name": tag_name,
        "name": name,
        "created_at": created_at,
        "published_at": published_at,
        "draft": draft,
        "prerelease": prerelease,
        "author": {"login": author_login},
    }


@dataclass(slots=True)
class ReleaseCollectionReport:
    """Render release inventories collected for a repository selection."""

    results: list[RepoResult] = field(default_factory=list)
    verbose: bool = False

    def add(self, result: RepoResult) -> None:
        self.results.append(result)

    def document(self) -> dict[str, object]:
        return {
            "summary": {
                "repos_scanned": len(self.results),
                "releases": sum(
                    len(releases)
                    for result in self.results
                    if isinstance((releases := result.results.get("releases")), list)
                ),
            },
            "repositories": [
                {
                    "owner": result.owner,
                    "repo": result.repo,
                    "repository": f"{result.owner}/{result.repo}",
                    "releases": result.results.get("releases"),
                    **report_metadata(result),
                }
                for result in self._sorted_results()
            ],
        }

    def render(self, format: str) -> str:
        style = ReportStyle.from_format(format)
        if isinstance(style, JSONReportStyle):
            return style.render_document(self.document())
        lines = self._summary_lines()
        if isinstance(style, PlainReportStyle):
            for result in self._sorted_results():
                lines.extend(_plain_repository_lines(result, self.verbose))
            return style.render_lines(lines)
        assert isinstance(style, TableReportStyle)
        if self.results:
            lines.extend(
                ["", style.header(_TABLE_COLUMNS), style.separator(_TABLE_COLUMNS)]
            )
            for result in self._sorted_results():
                lines.extend(
                    style.row(_TABLE_COLUMNS, row) for row in _table_rows(result)
                )
        return style.render_lines(lines)

    def _sorted_results(self) -> list[RepoResult]:
        return sorted(self.results, key=lambda result: (result.owner, result.repo))

    def _summary_lines(self) -> list[str]:
        summary = self.document()["summary"]
        assert isinstance(summary, dict)
        return [
            _fmt("Repos scanned:", summary["repos_scanned"]),
            _fmt("Releases:", summary["releases"]),
        ]


_TABLE_COLUMNS = [
    TableColumn("Repository", 32),
    TableColumn("Tag", 20),
    TableColumn("Title", 24),
    TableColumn("Created", 22),
    TableColumn("Published", 22),
    TableColumn("Draft", 7),
    TableColumn("Prerelease", 11),
    TableColumn("Author", 20),
]


def _plain_repository_lines(result: RepoResult, verbose: bool = False) -> list[str]:
    releases = result.results.get("releases")
    lines = ["", f"{result.owner}/{result.repo}"]
    if not isinstance(releases, list):
        lines.append(f"  Releases: {display_metric(result, 'releases', releases)}")
        return lines
    if not releases:
        lines.append("  Releases: None")
        return lines
    lines.append("  Releases:")
    messages = result.results.get("_release_messages", [])
    for index, release in enumerate(releases):
        if not isinstance(release, Mapping):
            continue
        lines.append(f"    {_release_label(release)}")
        author = release.get("author")
        login = author.get("login") if isinstance(author, Mapping) else None
        for label, value in (
            ("Title", release.get("name")),
            ("Created", release.get("created_at")),
            ("Published", release.get("published_at")),
            ("Draft", release.get("draft")),
            ("Prerelease", release.get("prerelease")),
            ("Author", login),
        ):
            lines.append(f"      {label}: {value if value is not None else 'N/A'}")
        if verbose and isinstance(messages, list) and index < len(messages):
            message = messages[index]
            if isinstance(message, str) and message:
                lines.append("      Message:")
                lines.extend(f"        {line}" for line in message.splitlines())
    return lines


def _table_rows(result: RepoResult) -> list[list[object]]:
    repository = f"{result.owner}/{result.repo}"
    releases = result.results.get("releases")
    if not isinstance(releases, list):
        return [
            [
                repository,
                display_metric(result, "releases", releases),
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
            ]
        ]
    if not releases:
        return [[repository, "None", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"]]
    return [
        _table_row(repository, release)
        for release in releases
        if isinstance(release, Mapping)
    ]


def _table_row(repository: str, release: Mapping[str, object]) -> list[object]:
    author = release.get("author")
    author_login = author.get("login") if isinstance(author, Mapping) else None
    values = [
        repository,
        release.get("tag_name", "N/A"),
        release.get("name") or "N/A",
        release.get("created_at") or "N/A",
        release.get("published_at") or "N/A",
        release.get("draft", "N/A"),
        release.get("prerelease", "N/A"),
        author_login or "N/A",
    ]
    return values


def _release_label(release: Mapping[str, object]) -> str:
    tag = release.get("tag_name", "N/A")
    states = []
    if release.get("draft"):
        states.append("draft")
    if release.get("prerelease"):
        states.append("prerelease")
    suffix = f" ({', '.join(states)})" if states else ""
    return f"{tag}{suffix}"


def _fmt(label: str, value: object) -> str:
    return f"{label:<26}{value!s:>8}"


@dataclass(frozen=True, slots=True)
class ReleaseMode:
    """Discovered mode definition for release inventory reporting."""

    name: str = "release"
    combine_key: str = "050"

    @property
    def command(self) -> click.Command:
        return release

    def new_collection(self, options: dict) -> ReleaseCollectionReport:
        return ReleaseCollectionReport(verbose=bool(options.get("verbose")))

    def new_processor(self, owner, repo, gh, monitor, options, *, owner_type=None):
        return ReleaseRepoProcessor(
            owner, repo, gh, monitor, options=options, owner_type=owner_type
        )


MODE = ReleaseMode()


@click.command()
@click.option("--prerelease", is_flag=True, help="Include prereleases")
@click.option(
    "--limit",
    type=click.IntRange(min=1),
    default=None,
    help="Maximum releases per repository",
)
@click.option("--last", is_flag=True, help="Show only the first matching release")
@click.option("--plain", "format_plain", is_flag=True, default=False)
@click.option("--table", "format_table", is_flag=True, default=False)
@click.option("--json", "format_json", is_flag=True, default=False)
@click.option(
    "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Write the final report to a file",
)
@click.pass_context
def release(
    ctx: click.Context,
    prerelease: bool,
    limit: int | None,
    last: bool,
    format_plain: bool,
    format_table: bool,
    format_json: bool,
    output: Path | None,
) -> None:
    """Scan for GitHub releases."""
    if last and limit is not None:
        raise click.UsageError("--last and --limit cannot be combined")
    selected_format = output_format(
        plain=format_plain, table=format_table, json_format=format_json
    )
    try:
        collection = asyncio.run(
            run_mode(
                ctx.obj["cfg"],
                MODE,
                {
                    "format": selected_format,
                    "verbose": ctx.obj["cfg"].get("verbose", False),
                    "prerelease": prerelease,
                    "limit": 1 if last else limit,
                },
            )
        )
    except FatalError as error:
        log.error(error.message)
        sys.exit(error.exit_code)
    write_report(collection.render(selected_format), output)
    if getattr(collection, "exit_code", 0) == 4:
        log.error("rate limited; wrote incomplete report")
        sys.exit(4)
    if getattr(collection, "exit_code", 0) == 8:
        log.error(
            "unavailable explicit repository; wrote report with missing expected data"
        )
        sys.exit(8)
