# Add activity processor

## Problem

Current reports explain repository posture and release drift but not maintenance activity. A
repository may have no release drift while inactive, or many issues while still being actively
maintained.

## Outcome

Add a reportable `activity` mode backed by `ActivityRepoProcessor`. It will provide lifecycle,
recency, contributor, Dependabot, and workflow-health metrics in plain, table, and JSON formats.

## Scope

- Default-branch and repository-wide commit recency, default-branch commit total, release, merged
  pull-request, and contributor metrics.
- Pull-request and issue lifecycle totals, open-backlog age, and stale-pull-request metrics.
- Dependabot open, merged, ignored, and abandonment-notice signals.
- Bounded workflow recency, conclusion, retry, success-rate, and grouped failure metrics.
- Plain rendering of release and backlog-age timestamps, and per-repository contributor counts
  without a misleading collection-wide identity total.
- `--since` activity window, defaulting to 30 days; `--stale-days`, defaulting to 30; and
  `--depth` for Dependabot abandonment search, defaulting to 100 (`0` is unlimited).
- Mode discovery, `combo` composition, packaged JSON schema, and documentation.
- Activity controls (`--since`, `--stale-days`, and `--depth`) forwarded by `combo`.

## Boundaries

- Activity is distinct from release-relative drift, issue posture, and security posture.
- Commit totals apply only to the default branch.
- Workflow retrieval is bounded, while Dependabot comment search defaults to a bounded depth and
  may be made unlimited only with explicit `--depth 0`; neither includes logs, secrets, or
  unrelated comment text.
- No GitHub mutation or compliance judgement.
- Optional GitHub security or scanning features that are disabled remain reportable availability
  data and are not operational errors.
- Every reported pull-request and workflow timestamp is validated before it is sorted or rendered;
  an invalid upstream value makes only that metric group unavailable.

## Assumptions

- A 30-day default activity window is useful for routine scans; 60- and 90-day views are obtained
  by supplying a corresponding `--since` timestamp.
- Workflow success rate uses only `success` and `failure` conclusions within the 20 most recent
  completed runs; skipped, cancelled, and other conclusions do not affect it.

## Verification

Unit tests will cover each lifecycle classification, bot exclusion, date boundaries, stale
threshold, Dependabot abandonment detection and redaction, bounded workflow aggregation,
complete pull-request/workflow timestamp validation, partial-result handling, all output formats,
`combo`, and JSON-schema validation.
