# Implementation tasks: Improve Dependabot report

- [x] 1. Add activity Dependabot lifecycle timestamp coverage
  - [x] 1.1 Extend `tests/unit/test_activity_processor.py` fixtures and assertions for oldest
    open, latest merged, latest closed-without-merge, empty lifecycle categories, and the
    `closedAt` GraphQL projection.
  - [x] 1.2 Extend activity rendering/schema tests for the expanded
    `dependabot_pull_requests` record and its null values.

- [x] 2. Implement activity Dependabot lifecycle timestamps
  - [x] 2.1 Update `src/ghbot/modes/activity.py` to project `closedAt`, validate timestamps, and
    calculate the three aggregate Dependabot dates with existing unavailable behaviour.
  - [x] 2.2 Update `src/ghbot/schemas/activity/1.0.json` and activity plain rendering while
    retaining existing counts and compact-table columns.

- [x] 3. Add security severity-age collection coverage
  - [x] 3.1 Extend `tests/unit/test_security_processor.py` for normalised severity counts,
    earliest `created_at` selection, zero categories, disabled features, and recoverable errors.
  - [x] 3.2 Extend `tests/unit/test_security_report.py` for summary minima across repositories
    and partial-availability aggregation.

- [x] 4. Implement activity workflow failure separation
  - [x] 4.1 Extend `tests/unit/test_activity_processor.py` and
    `tests/unit/test_activity_report_mode.py` for default- and non-default-branch failures,
    zero groups, activity-window workflow breakdowns, and unavailable branch classification.
  - [x] 4.2 Update `src/ghbot/modes/activity.py` and `src/ghbot/schemas/activity/1.0.json` to
    retain the default branch, project `head_branch`, publish `failure_branches`, and render the
    two groups without changing overall workflow totals or compact-table columns.

- [x] 5. Implement security severity-age collection and aggregation
  - [x] 5.1 Update `src/ghbot/modes/security.py` to calculate the fixed severity timestamp map
    during the existing alert iteration and to aggregate per-severity minima.
  - [x] 5.2 Keep disabled features quiet and unavailable, and pair recoverable alert failures with
    their count and timestamp mappings.

- [x] 6. Add security contract and rendering coverage
  - [x] 6.1 Extend `tests/unit/test_report_schemas.py` to validate required timestamp keys,
    nullable values, and invalid timestamp-map shapes.
  - [x] 6.2 Extend security JSON/plain rendering tests for labelled severity counts and oldest
    alert dates while confirming the compact table remains count-focused.

- [x] 7. Implement security report contract and documentation
  - [x] 7.1 Update `src/ghbot/schemas/security/1.0.json` and `src/ghbot/modes/security.py` to
    publish the new repository and summary mapping.
  - [x] 7.2 Update `README.md` with the activity lifecycle dates, Dependabot alert severity ages,
    null/unavailable semantics, and the separate inactivity-abandonment signal.

- [x] 8. Reconcile report-contract verification
  - [x] 8.1 Run focused activity and security tests after the implementation slices, then the
    repository quality gates recorded in the design.

- [x] 9. Address accepted contract-review findings
  - [x] 9.1 Validate Dependabot alert `created_at` values and retain paired unavailable-data
    semantics for malformed alert timestamps, with focused processor coverage.
  - [x] 9.2 Require and constrain activity workflow branch-failure groups in the JSON schema, with
    schema rejection coverage.

- [x] 10. Address accepted re-review findings
  - [x] 10.1 Normalise all new Dependabot lifecycle and alert timestamps to UTC/Z before selecting
    and reporting them, with mixed-offset coverage.
  - [x] 10.2 Render zero-valued default- and non-default-branch failure categories for clean
    activity periods, with plain-output coverage.

- [x] 11. Address accepted external review findings
  - [x] 11.1 Normalise workflow completion times to UTC/Z; retain a valid default-branch name
    when commit data is partial; and report default, non-default, and unknown branch groups with
    their workflow breakdowns in JSON and plain output.
  - [x] 11.2 Require state-specific lifecycle timestamps for counted Dependabot PR outcomes;
    update the activity schema and documentation; and cover the `closedAt` projection,
    incomplete lifecycle data, branch classification, and partial core data.
