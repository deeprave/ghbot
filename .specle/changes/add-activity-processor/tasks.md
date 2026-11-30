# Tasks: Activity processor

- [x] 1. Establish activity-mode contracts and options.
  - [x] 1.1 Add combo coverage showing malformed `--since` is rejected before scanning. (`tests/unit/test_combo.py`)
  - [x] 1.2 Reuse activity's `--since` validation callback in combo. (`src/ghbot/combo.py`)

- [x] 2. Implement the shared activity result model and pure aggregation helpers.
  - [x] 2.1 Add unit tests for ISO-instant parsing, staleness/window boundaries, bot exclusion, Dependabot grouping, and nullable aggregation. (`tests/unit/test_activity_processor.py`)
  - [x] 2.2 Add typed activity records and pure projection/aggregation helpers that preserve fetched-empty versus unavailable data. (`src/ghbot/modes/activity.py`)

- [x] 3. Collect repository, branch, release, contributor, and issue metrics.
  - [x] 3.1 Add processor tests for default-branch count/recency, all-branch recency pagination, release data, contributor bot exclusion, and enabled/disabled issue states. (`tests/unit/test_activity_processor.py`)
  - [x] 3.2 Implement the core/branch GraphQL collectors and contributor REST collector with validated cursor handling and scoped result keys. (`src/ghbot/modes/activity.py`)

- [x] 4. Collect exact pull-request lifecycle and stale-backlog metrics.
  - [x] 4.1 Add tests for multi-page PR aggregation, open/merged/closed-without-merge counts, oldest-open, latest-merged, stale threshold, and malformed cursors. (`tests/unit/test_activity_processor.py`)
  - [x] 4.2 Implement paginated pull-request collection and aggregation without per-PR REST polling. (`src/ghbot/modes/activity.py`)

- [x] 5. Report Dependabot maintenance signals safely.
  - [x] 5.1 Add tests for both recognised Dependabot identities, open/merged/ignored counts, default depth limits, explicit unlimited depth, positive abandonment detection, and comment-body redaction. (`tests/unit/test_activity_processor.py`)
  - [x] 5.2 Implement depth-controlled Dependabot comment probes and retain only the documented signal and safe pull-request metadata. (`src/ghbot/modes/activity.py`)

- [x] 6. Collect bounded workflow-health metrics.
  - [x] 6.1 Add coverage that Failure rate uses only eligible activity-period runs. (`tests/unit/test_activity_processor.py`)
  - [x] 6.2 Calculate the plain Failure rate from activity-period eligible runs. (`src/ghbot/modes/activity.py`)

- [x] 7. Preserve partial-result and fatal-error semantics.
  - [x] 7.1 Add tests for fetched-empty, disabled, not-found/forbidden, recoverable REST and partial-GraphQL failures, no-reportable-data failure, and rate-limit propagation. (`tests/unit/test_activity_processor.py`)
  - [x] 7.2 Implement scoped unavailable-metric recording, safe monitor events, partial-result selection, and fatal-error re-raising. (`src/ghbot/modes/activity.py`)

- [x] 8. Render standalone activity reports.
  - [x] 8.1 Add table-header coverage for `Last default commit`. (`tests/unit/test_activity_report_mode.py`)
  - [x] 8.2 Rename the default-branch timestamp column. (`src/ghbot/modes/activity.py`)

- [x] 9. Package and validate the JSON-schema contract.
  - [x] 9.1 Add coverage that combined output is validated by its keyed standalone schemas without an envelope schema. (`tests/unit/test_report_schemas.py`, `tests/unit/test_schemas.py`)
  - [x] 9.2 Remove the combined schema resource and registry identity while retaining standalone schemas. (`src/ghbot/schemas/`, `pyproject.toml`)

- [x] 10. Integrate activity into combined reporting and user documentation.
  - [x] 10.1 Update combo/schema coverage for dynamic section composition. (`tests/unit/test_combo.py`, `tests/unit/test_report_composition.py`)
  - [x] 10.2 Document keyed standalone-schema validation for combo output. (`README.md`)
