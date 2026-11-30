# Add pull-request processor

## Problem

ghbot currently provides pull-request counts and selected operational signals, not a configurable
inventory for triage.

## Outcome

Add a standalone `pr` processor with GitHub-compatible state, sort, direction, and page-size
controls. It will report each pull request’s lifecycle, author, timestamps, draft and mergeability
state, labels, requested reviewers, and assignees.

## Scope

- `--state open|closed|all` (default `open`), `--sort created` (default), `--direction desc`
  (default), and `--per-page 100` (default).
- Paginated retrieval of pull-request records with bounded enrichment or GraphQL projection for
  mergeability and requested-reviewer details.
- Plain, table, JSON, output-file, and versioned-schema integration.
- Existing partial-result and fatal-error behaviour.

## Boundaries and assumptions

- The report is excluded from `combo`.
- Mergeability is current and may be temporarily unknown; it is not a promise of an eventual merge.
- Reviewer arrays identify active requested users and teams only; review history is out of scope.

## Verification

Unit tests will cover defaults and validation, state/sort/direction/page forwarding, pagination,
all nullable lifecycle fields, draft/mergeability states, labels/reviewers/assignees, partial
enrichment failure, rendering, and schema validation. The standard repository quality gates will
run through `uv run`.
