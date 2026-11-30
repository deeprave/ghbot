# Technical design: Activity processor

## Overview

Add a reportable `activity` mode backed by `ActivityRepoProcessor`. It describes repository
maintenance history and current operational momentum without redefining the existing release-drift,
issues, or security reports. The processor combines bounded GraphQL connections for repository,
branch, and pull-request data with REST listings for contributors and completed workflow runs.

The mode accepts `--since` as an ISO-8601 instant, `--stale-days` as a positive day count, and
`--depth` as a non-negative Dependabot abandonment-search limit. The first two default to 30;
`--depth` defaults to 100 and `--depth 0` explicitly requests an unlimited search. It participates
in `combo` under the next available report key and has a versioned packaged schema at
`ghbot://schemas/activity/1.0.json`.

## Architecture

```text
activity command
  └─ run_mode(cfg, ActivityRepoProcessor, ActivityCollectionReport, options)
       └─ one TaskPool task per selected repository
            └─ ActivityRepoProcessor.run()
                 ├─ GraphQL repository / default-branch / release query
                 ├─ paginated GraphQL branch heads
                 ├─ paginated GraphQL pull requests
                 ├─ bounded GraphQL Dependabot-comment probes
                 ├─ REST contributor listing
                 └─ REST completed-workflow-run listing
                      └─ RepoResult(activity metrics + availability metadata)
                           └─ ActivityCollectionReport
                                ├─ plain detailed repository blocks
                                ├─ compact table rows
                                └─ JSON document and activity schema
```

`ActivityMode` follows the discoverable `MODE` contract and supplies both a processor factory and
collection factory. `combine_key` makes it available to `combo`. The coordinator exposes
`--since`, `--stale-days`, and `--depth` and forwards them only to activity; omitted values retain
activity's defaults. The command validates mutually exclusive output format flags through
`output_format()` and writes output through `write_report()`.

## API and data collection

All calls remain inside `github_api_call()` and use `url_vars` for REST identifiers.

| Metric group | Source and bounded behaviour | Stored result |
| --- | --- | --- |
| Default-branch activity | A GraphQL repository query selects `defaultBranchRef.target` commit `committedDate` and `history(first: 1).totalCount`. Projection is independent from release and issues so a missing branch does not discard their data. | `default_branch_last_commit_at`, `default_branch_commit_count` |
| Any-branch activity | A paginated GraphQL `refs(refPrefix: "refs/heads/", first: 100, after: ...)` connection selects each commit head's `committedDate`; the maximum is retained. | `any_branch_last_commit_at` |
| Release and merged PR recency | The core query selects the latest release tag/publication. The complete PR connection supplies the maximum non-null `mergedAt`. | `latest_release`, `latest_merged_pull_request` |
| Contributors | `GET /repos/{owner}/{repo}/contributors` through `getiter`. Count distinct logins except accounts with API type `Bot` or a login ending `[bot]`; retain only that repository-local count. | `unique_contributors` |
| PR lifecycle and backlog | A paginated GraphQL pull-request connection explicitly requests `OPEN`, `CLOSED`, and `MERGED` states and selects number, state, author login, `createdAt`, `updatedAt`, `mergedAt`, and URL. One traversal produces all-time open, merged, and closed-without-merge counts, current open age, stale open count, and Dependabot categories. | `pull_requests`, `open_pull_requests`, `oldest_open_pull_request_at`, `stale_pull_requests`, `dependabot_pull_requests` |
| Issues | The core query first reads `hasIssuesEnabled`. When true, GraphQL issue connections supply open and closed totals; their sum is all-time opened, while the open total remains the current open count and supplies the oldest open creation timestamp. | `issues`, `open_issues`, `oldest_open_issue_at` |
| Dependabot abandonment | From the completed PR traversal, select the most recently updated Dependabot PRs, then newest comments for each. `--depth` limits both connections to 100 by default; zero follows both connections without a limit. Examine only Dependabot-authored text against a narrow recognised abandonment pattern and discard bodies immediately. | `dependabot_abandonment_notice` |
| Workflow health | `GET /repos/{owner}/{repo}/actions/runs?status=completed` supplies at most 20 completed runs. | `workflow` |

The pull-request connection is deliberately exhaustive: accurate all-time state totals, ignored
Dependabot counts, exact oldest-open/stale values, and latest merged time cannot be derived from a
single page. Pagination is cursor-validated (non-empty, non-repeated continuation cursors).
Only a completed pull-request traversal supplies Dependabot abandonment candidates; if it fails,
the abandonment metric is recorded unavailable rather than as an empty search. Every projected
pull-request timestamp (`createdAt`, `updatedAt`, and non-null `mergedAt`) and workflow-run
completion timestamp is validated before sorting or reporting. Timestamp parsing is scoped to its
owning metric group so an unexpected non-ISO value cannot fail the repository result.
The comment phase follows the explicit depth policy: by default it considers no more than 100
candidate PRs and 100 newest comments per candidate; `--depth 0` paginates both connections
without a limit. It stores only a positive abandonment signal and the matching PR's number, URL,
and updated timestamp; it never serialises comment text.

Failed workflow runs are only those with a `failure` conclusion and a timestamp within the activity
period. Workflow success rate is `success / (success + failure)` in the 20 returned completed-run
sample; skipped, cancelled, and every other conclusion are excluded. It is represented as a
fractional JSON number; an empty eligible set has a `null` rate. The workflow result retains success
and failure counts, the last success and failure timestamps, and activity-period failure groups by
workflow name with each group's count and latest timestamp. The latest completed run provides its
conclusion and, when it has a `failure` conclusion, its attempt number.

## Result and report model

Each repository document retains stable, grouped keys. Values are ISO-8601 timestamps or `null`;
fetched-empty collections are empty arrays and fetched counts are zero.

```json
{
  "repository": "owner/repository",
  "default_branch_last_commit_at": "2026-11-20T04:12:00Z",
  "any_branch_last_commit_at": "2026-11-25T11:30:00Z",
  "default_branch_commit_count": 123,
  "latest_release": {"tag": "v1.0.0", "published_at": "2026-10-01T00:00:00Z"},
  "pull_requests": {"opened": 42, "merged": 31, "closed_without_merge": 5},
  "open_pull_requests": {"count": 6, "oldest_created_at": "2026-09-01T00:00:00Z"},
  "stale_pull_requests": {"count": 2, "oldest_updated_at": "2026-09-03T00:00:00Z"},
  "issues": {"opened": 8, "closed": 17, "open_count": 3, "oldest_open_created_at": null},
  "dependabot_pull_requests": {"open": 1, "merged": 8, "ignored": 2},
  "dependabot_abandonment_notice": null,
  "workflow": {"latest_conclusion": "success", "latest_attempt": null, "success_rate": 0.9,
    "success_count": 9, "failure_count": 1, "last_success_at": "2026-11-26T00:00:00Z",
    "last_failure_at": "2026-11-20T00:00:00Z", "failure_workflows": []}
}
```

`issues` is `null` with unavailable metadata when the feature is inaccessible; it is
`{"enabled": false, ...}` (with all counts `null`) when the repository has issues disabled.
That prevents a disabled feature from resembling an empty issue backlog. `unavailable`, `status`,
and `reason` use the shared `report_metadata()` representation.

Plain output presents a concise aggregate followed by one labelled repository block containing every
collected group: branch recency/count, release and merged-PR recency, contributors, PR and issue
lifecycle/backlog, Dependabot metrics and abandonment notice, and workflow health. Workflow health
has an indented Success block with rate, count, and last timestamp. If activity-period failures
exist, it adds an indented `Failures (activity period)` block with rate, count, last timestamp, and
groups by workflow name. Each nested
group has a dedicated human-readable formatter: plain output never uses Python or JSON mapping
representations. Table output retains default commit, contributor, open/stale PR, and Dependabot
columns, and replaces its ambiguous Workflow column with Success rate, Last success, and Last
failure. Release publication, oldest open PR/issue, and oldest stale-PR timestamps appear with
their corresponding plain-text metrics. Contributor counts are per repository; the collection
summary does not claim a global unique-contributor count. Collection summary totals are emitted
only when every contributing repository has the relevant fetched metric; otherwise the summary is
`null` and indicates incomplete data.
The report document does not carry a schema ID; consumers obtain it from `ghbot --schema activity`
or `ghbot --schema --list`.

The schema package registers `activity: "activity/1.0.json"`, requires every stable repository
metric key, validates each nullable nested release, pull-request, issue, Dependabot, and workflow
shape, and is included in the package-data configuration and schema-command listing. `combo`
embeds the mode's existing activity document unchanged while forwarding activity-only controls.
It has no envelope schema: consumers validate each dynamically composed keyed section against its
standalone schema.

## Partial and fatal failures

The processor treats each data group independently. It consumes
`GitHubGraphQLPartialDataError` deliberately: usable projected data is retained, while an error
path invalidates only the metric group that depends on it. A field error affecting a PR node, for
example, makes PR-derived and Dependabot metrics unavailable rather than treating the connection
as empty. A malformed connection or cursor has the same scoped unavailable outcome.

| Condition | Result |
| --- | --- |
| Fetched empty release, workflow runs, branches, or PRs | Valid empty/`null` value, no error |
| Issues disabled | Explicit not-applicable issue representation, not zero counts |
| `GitHubNotFoundError` or permission failure for an independent group | Mark only its metrics unavailable with the established reason and continue |
| Recoverable API/GraphQL/malformed-response failure | Safe fetch event, scoped unavailable metadata, partial result when any other activity data exists |
| Optional GitHub feature is disabled or not enabled | Preserve unavailable report metadata and emit a debug monitor event rather than an error |
| No reportable group is available | Failed repository result |
| Primary/secondary rate limits or another `FatalError` | Re-raise unchanged to the shared runner and rate-limit policy |

No raw API payload, comment body, token, or inaccessible private-resource detail is logged.

## Test strategy

Add focused behavioural coverage for the new mode:

- CLI option parsing, ISO timestamp/positive stale-day/non-negative-depth validation, discovery, `combo`, and output-file behaviour.
- GraphQL pagination, cursor validation, metric aggregation, exact Dependabot classification, bot exclusion, and activity-window/staleness boundaries.
- Depth-limited and explicit-unlimited abandonment probes and body redaction, including a recognised positive signal and ordinary Dependabot comments.
- Issue-disabled, fetched-empty, unavailable, partial GraphQL, malformed-response, and rate-limit semantics.
- Completed-workflow aggregation with only `success`/`failure` rate inputs, activity-period failure
  groups by workflow, and the 20-run limit.
- Plain/table/JSON rendering of every report group, unavailable summary semantics, strict schema registration, and JSON-schema validation.
- Independent core-group projection, failed-PR prerequisite handling, comprehensive scoped
  pull-request/workflow timestamp validation, per-repository contributor-only summaries, and debug
  logging for expected disabled GitHub features.

Run the mandatory repository gates through `uv run`:

```bash
uv run pytest -v -Werror -Walways
uv run ruff check
uv run ty check src/
uv run ruff format --check
```
