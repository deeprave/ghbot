# Design: Improve Dependabot report

## Overview

Extend the existing activity pull-request loop, workflow-run loop, and security Dependabot-alert
loop in place. No new endpoint, mode, or pagination path is needed. The activity result gains
three Dependabot timestamps and branch-separated workflow failures; the security result gains a
fixed-shape map of oldest alert timestamps keyed by existing severity categories.

Affected capabilities: **MODIFIED** `activity` and `security` report contracts. No capability
record currently exists; the change does not add or delete a processor capability.

## Architecture

```text
ActivityRepoProcessor._fetch_pull_requests()
  GraphQL pullRequests(states: OPEN, CLOSED, MERGED)
    └─ project createdAt, mergedAt, closedAt as canonical UTC/Z instants
       └─ classify Dependabot lifecycle and select oldest/latest timestamps
          └─ dependabot_pull_requests result and activity schema/plain renderer

ActivityRepoProcessor._fetch_core_activity() + _fetch_workflow_health()
  defaultBranchRef.name + Actions workflow-run head_branch
    └─ classify failed runs as default, non-default, or unknown branch
       └─ branch failure groups in workflow result and activity schema/plain renderer

SecurityRepoProcessor._fetch_dependabot_alerts()
  REST getiter(.../dependabot/alerts?state=open)
    └─ classify existing normalised severity and validate/normalise created_at to UTC/Z
       └─ severity counts + oldest timestamp per severity
          └─ collection minimum aggregation, security schema/plain renderer
```

The existing Dependabot abandonment-notice scan remains unchanged. It continues to inspect
Dependabot comments for an explicit stopped-monitoring message bounded by `--depth`.

## API and data

### Activity

Add `closedAt` to `_ACTIVITY_PULL_REQUESTS_QUERY` and validate it in the pull-request projection.
`mergedAt` is required for a `MERGED` node and `closedAt` is required for a `CLOSED` node; a
missing or malformed state-required timestamp makes the complete Dependabot pull-request metric
unavailable rather than emitting a non-zero category with a null date.
The collection loop will retain only the following aggregate values, rather than individual PR
payloads:

```json
"dependabot_pull_requests": {
  "open": 2,
  "merged": 4,
  "ignored": 1,
  "oldest_open_created_at": "2026-01-04T10:00:00Z",
  "latest_merged_at": "2026-11-02T09:00:00Z",
  "latest_closed_without_merge_at": "2026-10-15T16:00:00Z"
}
```

Each timestamp is `null` when the corresponding count is zero. The existing count keys retain
their meanings. Valid source timestamps are converted to canonical UTC/Z strings before selection
and output. A failed pull-request collection continues to make the complete mapping unavailable,
including all timestamps.

### Workflow health

Retain the current overall workflow fields (`failure_count`, `last_failure_at`, and
`failure_workflows`) and add a branch-separated detail mapping:

```json
"failure_branches": {
  "default_branch": {
    "count": 1,
    "last_failure_at": "2026-11-22T09:00:00Z",
    "workflows": [{"name": "Test", "count": 1, "last_failure_at": "2026-11-22T09:00:00Z"}]
  },
  "non_default_branches": {
    "count": 3,
    "last_failure_at": "2026-11-25T08:00:00Z",
    "workflows": [{"name": "Lint", "count": 3, "last_failure_at": "2026-11-25T08:00:00Z"}]
  },
  "unknown_branch": {
    "count": 1,
    "last_failure_at": "2026-11-26T08:00:00Z",
    "workflows": [{"name": "Test", "count": 1, "last_failure_at": "2026-11-26T08:00:00Z"}]
  }
}
```

Store a valid default branch name transiently from the existing core GraphQL response before
validating commit-specific fields. The workflow REST projection adds `head_branch`; a failure is
in `default_branch` when a usable branch name equals the configured default branch, in
`non_default_branches` when it is usable but differs, and in `unknown_branch` when it is absent or
unusable. This is deliberately not called a pull-request bucket: a non-default run can also be
triggered by a branch push or manual dispatch. Workflow completion timestamps are normalised to
UTC/Z before grouping. All three branch groups use the current activity-window rule for their
workflow-name breakdowns and retain zero/`null`/empty values when clean. The schema requires the
branch mapping when workflow health is present and constrains every nested workflow entry to
`name`, `count`, and `last_failure_at`.

### Security

The existing Dependabot alert REST payload provides `created_at`; validate and normalise each
offset-aware ISO-8601 instant to UTC/Z before deriving a second fixed-shape map while incrementing
the existing count map:

```json
"dependabot_alerts_by_severity": {
  "critical": 1, "high": 2, "medium": 0, "low": 0, "other": 0
},
"oldest_dependabot_alert_created_at_by_severity": {
  "critical": "2026-06-02T09:00:00Z",
  "high": "2026-08-14T14:30:00Z",
  "medium": null,
  "low": null,
  "other": null
}
```

The key set is always `critical`, `high`, `medium`, `low`, and `other`; `moderate` continues to
normalise to `medium`. The collection report reduces each key using the earliest available
timestamp across repositories. It uses the existing availability policy: a summary mapping is
`null` only if no repository supplied an available timestamp map; otherwise unavailable
repositories do not erase available aggregate data.

Add a nullable `severity_timestamps` schema definition to the security schema, and extend the
activity Dependabot totals and workflow definitions with their new nullable structures. Retain
both existing schema identifiers (`ghbot://schemas/activity/1.0.json` and
`ghbot://schemas/security/1.0.json`) as additive 1.0 contract evolutions consistent with the
existing report-schema practice.

## Error handling

| Condition | Activity behaviour | Security behaviour |
| --- | --- | --- |
| Empty lifecycle/severity category | Retain count and report its timestamp as `null` | Retain zero count and report its timestamp as `null` |
| Disabled/inaccessible feature | Existing unavailable mapping for all Dependabot PR data | Existing unavailable/omitted Dependabot alert data; do not create a partial result solely for a disabled feature |
| Recoverable API or malformed timestamp | Existing partial result and unavailable PR mapping | Existing partial result and unavailable paired alert data |
| Workflow data unavailable | Existing workflow value is unavailable | Not applicable |
| Default branch unavailable | Preserve general workflow health; report `failure_branches` as unavailable | Not applicable |
| Rate limit | Re-raise unchanged | Re-raise unchanged |

Timestamps are validated as offset-aware ISO-8601 instants, normalised to canonical UTC/Z strings,
and then compared. No raw alert payload or comment body is retained or logged.

## Report rendering

- Activity JSON includes the expanded `dependabot_pull_requests` mapping. Plain output renders
  counts and their available lifecycle timestamps on the Dependabot line or its indented
  continuation. It renders default-branch, non-default-branch, and unknown-branch workflow
  categories as distinct nested groups, including each group's workflow-name breakdown and
  zero-valued clean categories. The compact activity table remains
  unchanged.
- Security JSON includes the timestamp map in every repository result and summary. Plain output
  keeps the existing severity-count line and adds an explicit oldest-alert-by-severity line using
  the same ordered categories. The compact security table remains count-focused.
- README documents source fields, normalisation, null semantics, summary aggregation, and that
  the inactivity/abandonment signal is separate from alert ages.

## Test strategy

- Activity processor: mixed Dependabot/non-Dependabot states across pages; earliest open,
  latest merged, latest closed-without-merge, empty category values, and mixed-offset UTC/Z
  normalisation; query and unavailable behaviour.
- Workflow processor and rendering: mixed default/non-default/unknown failures, zero-count
  groups, UTC/Z completion timestamps, activity-window workflow breakdowns, preservation of a
  valid default branch name when commit data is partial, JSON/plain labels, and unchanged overall
  workflow totals.
- Activity rendering and schema: expanded mapping in JSON/plain output and schema validation.
- Security processor: mixed severities including `moderate` and `other`, earliest date selection,
  mixed-offset UTC/Z normalisation, zero categories, and paired unavailable data.
- Security collection, rendering, and schema: cross-repository timestamp minima, partial
  availability, JSON/plain labels, fixed keys, null values, and invalid schema shapes.
- Run `uv run pytest -v -Werror -Walways`, `uv run ruff check`, `uv run ty check src/`, and
  `uv run ruff format --check`.
