from ghbot.modes.release import ReleaseCollectionReport
from ghbot.processor import RepoResult, record_unavailable


def _release(tag: str, *, draft: bool = False) -> dict[str, object]:
    return {
        "tag_name": tag,
        "name": None,
        "created_at": "2026-12-01T00:00:00Z",
        "published_at": "2026-12-02T00:00:00Z",
        "draft": draft,
        "prerelease": False,
        "author": {"login": "octocat"},
    }


def test_document_sorts_repositories_and_summarises_releases():
    report = ReleaseCollectionReport()
    report.add(RepoResult("zeta", "empty", results={"releases": []}))
    report.add(
        RepoResult(
            "alpha", "project", results={"releases": [_release("v2"), _release("v1")]}
        )
    )

    document = report.document()

    assert document["summary"] == {"repos_scanned": 2, "releases": 2}
    assert [entry["repository"] for entry in document["repositories"]] == [
        "alpha/project",
        "zeta/empty",
    ]
    assert document["repositories"][0]["releases"][0]["tag_name"] == "v2"


def test_plain_report_distinguishes_empty_and_unavailable_releases():
    unavailable = RepoResult("alpha", "unavailable", results={"releases": None})
    unavailable.status = "partial"
    record_unavailable(unavailable, "releases", reason="forbidden")
    report = ReleaseCollectionReport(
        [
            unavailable,
            RepoResult("zeta", "empty", results={"releases": []}),
            RepoResult(
                "alpha", "releases", results={"releases": [_release("v1", draft=True)]}
            ),
        ]
    )

    rendered = report.render("plain")

    assert "Repos scanned:" in rendered
    assert "Releases:" in rendered
    assert "alpha/releases" in rendered
    assert "v1 (draft)" in rendered
    assert "zeta/empty" in rendered
    assert "  Releases: None" in rendered
    assert "alpha/unavailable" in rendered
    assert "N/A (forbidden)" in rendered


def test_table_report_has_one_row_per_release_and_retains_empty_repositories():
    report = ReleaseCollectionReport(
        [
            RepoResult("owner", "empty", results={"releases": []}),
            RepoResult(
                "owner",
                "releases",
                results={"releases": [_release("v2"), _release("v1", draft=True)]},
            ),
        ]
    )

    rendered = report.render("table")

    assert "|Repository" in rendered
    assert "|Tag" in rendered
    assert rendered.count("owner/releases") == 2
    assert rendered.count("owner/empty") == 1
    assert "v1" in rendered
    assert "v2" in rendered


def test_table_keeps_release_title_with_pipe_and_newline_in_one_cell():
    release = _release("v1")
    release["name"] = "API | CLI\nRelease"
    report = ReleaseCollectionReport(
        [RepoResult("owner", "repo", results={"releases": [release]})]
    )

    rendered = report.render("table")

    row = next(line for line in rendered.splitlines() if "owner/repo" in line)
    assert r"API \| CLI Release" in row
    assert len(rendered.splitlines()) == 6


def test_json_rendering_matches_document():
    report = ReleaseCollectionReport(
        [RepoResult("owner", "repo", results={"releases": [_release("v1")]})]
    )

    rendered = report.render("json")

    assert '"repository": "owner/repo"' in rendered
    assert '"tag_name": "v1"' in rendered


def test_release_metadata_and_verbose_message_are_rendered_by_format():
    release = _release("v1", draft=True)
    release["name"] = "First release"
    result = RepoResult(
        "owner",
        "repo",
        results={
            "releases": [release],
            "_release_messages": ["Release notes\nMore details"],
        },
    )
    report = ReleaseCollectionReport([result], verbose=True)

    plain = report.render("plain")
    table = report.render("table")
    for value in (
        "v1",
        "First release",
        "2026-12-01T00:00:00Z",
        "2026-12-02T00:00:00Z",
        "octocat",
    ):
        assert value in plain
        assert value in table
    assert "Draft: True" in plain
    assert "Prerelease: False" in plain
    assert "Release notes" in plain and "More details" in plain
    assert "Release notes" not in table
    assert "Release notes" not in report.render("json")
    assert "Release notes" not in ReleaseCollectionReport([result]).render("plain")
