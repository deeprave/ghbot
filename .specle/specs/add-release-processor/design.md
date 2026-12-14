# Design: release processor

## Overview

Add a discoverable, combinable `release` mode that retrieves every GitHub release for each
selected repository through the paginated REST releases endpoint. The mode projects only the
defined release metadata, preserves returned ordering, and uses the established `RepoResult` and
collection-report conventions for availability and output.

Affected capabilities:

- **ADDED**: full GitHub release inventory report.
- **MODIFIED**: discovered reportable-mode and schema registries gain the `release` entry.

No capability records currently exist under `.specle/capability/`.

## Architecture

```text
release CLI command
  -> run_mode(cfg, ReleaseMode)
    -> ReleaseRepoProcessor.run()
      -> github_api_call(gh) + gh.getiter(/repos/{owner}/{repo}/releases)
      -> project public release fields and retain an optional private release message
    -> ReleaseCollectionReport
      -> plain/table renderer or JSON document
      -> report outcome metadata and --output handling

Mode discovery -> ReleaseMode (combine_key "050") -> combo section
Schema registry -> release/1.0.json -> ghbot --schema release
```

`ReleaseMode` follows the discovered-mode contract and exposes a collection factory, so it is
automatically registered as both a standalone CLI command and a combo section. Its `050` key
places it after the existing security, issues, drift, and activity sections.

## API and data

The processor calls:

```text
GET /repos/{owner}/{repo}/releases
```

via `gh.getiter`, which follows GitHub pagination. Every returned entry is projected to:

```json
{
  "tag_name": "v1.3.0",
  "name": "1.3.0",
  "created_at": "2026-12-10T00:00:00Z",
  "published_at": "2026-12-10T01:00:00Z",
  "draft": false,
  "prerelease": false,
  "author": {"login": "octocat"}
}
```

`name`, `published_at`, and `author.login` are nullable. `author` is represented as an object
with nullable `login`, so an omitted GitHub author remains distinguishable from a failed fetch.
`tag_name`, `created_at`, `draft`, and `prerelease` are retained as returned release facts.
Drafts and prereleases are included without filtering.

GitHub's returned release body is retained separately from the public release record as an
optional release message only for verbose plain output. It is not added to the JSON document or schema. The root CLI records the
global `--verbose` choice in mode configuration; standalone and combo release collections use that
option only for plain rendering.

The collection JSON document has a summary with `repos_scanned` and `releases`, plus a sorted
`repositories` list. Each repository contains `owner`, `repo`, `repository`, `releases`, and
the shared status/unavailable metadata when applicable. The packaged `release/1.0.json` schema
defines this document and is registered as the current release schema.

## Error handling

| Situation | Result |
| --- | --- |
| Successful empty page sequence | `releases: []`; success, not unavailable. |
| Recoverable GitHub API error | `releases: null`; mark only `releases` unavailable with the existing reason mapping; retain a partial result. |
| Invalid release payload/projection | Treat as a recoverable release-data error using the same unavailable path. |
| Primary/secondary rate limit or fatal error | Propagate unchanged to the shared runner. |
| Unexpected processor error | Preserve the existing failed-result containment convention. |

The normal runner retains explicit-repository availability and process exit-code behaviour; the
mode does not add special handling for discovery failures.

## Report and output rendering

Plain output starts with the collection summary, then prints each repository heading followed by
an indented release block with tag, title, creation and publication times, lifecycle state, and
author. When verbose output is enabled, a non-empty release message follows that block. A
repository with no releases states `None`; an unavailable collection is rendered through
`display_metric` so the availability reason is visible.

Table output uses one row per release, making multi-release repositories usable in terminal and
Markdown renderers. It includes repository, tag, title, creation and publication times,
draft/prerelease flags, and author. Empty or unavailable repositories remain visible with the
established N/A treatment. It does not include potentially multi-line release messages.
All report modes use the shared Markdown table renderer. It escapes backslashes and pipes and
normalises line breaks once at the rendering boundary; callers pass unescaped values. Existing
headings, ordering, and applicable alignment remain stable.

JSON emits the exact schema document. `--output` writes the same selected renderer. The combo
report includes the release document as a `release` section rather than defining a separate
combined schema.

## Test strategy

- Processor tests cover projection, nullable optional fields and messages, drafts/prereleases,
  multi-page retrieval, fetched-empty collections, recoverable unavailable results, and primary,
  secondary, and ordinary-fatal propagation.
- Collection tests cover summary aggregation, complete plain/table/JSON metadata rendering,
  verbose-message omission/inclusion, unavailable metadata, combo section composition, discovery,
  and schema validation.
- Run the repository quality gates through `uv run`: pytest with warnings as errors, Ruff check,
  ty, and Ruff format check.
