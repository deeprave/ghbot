# Improve Dependabot activity reporting

## Problem

The activity report reduces Dependabot pull-request history to `open`, `merged`, and `ignored`
counts. It cannot show the age of the oldest outstanding Dependabot update, nor when Dependabot
last merged or closed an update without merging it. Separately, the security report counts
Dependabot alerts by severity but cannot show the age of the oldest alert in each severity.
Workflow health also reports a single failed-run count, obscuring whether failures occurred on the
default branch or non-default branches where pull-request work commonly runs.

## Outcome

Extend the activity report's Dependabot statistics with these lifecycle timestamps:

- the `created_at` of the oldest open Dependabot pull request;
- the `merged_at` of the latest merged Dependabot pull request; and
- the close time of the latest Dependabot pull request closed without merging.

Extend the security report with the existing Dependabot alert severity counts and the validated
oldest alert `created_at` for every severity category.

Split workflow failures between default-branch, non-default-branch, and unknown-branch runs so
default-branch failures are immediately distinguishable without mislabelling incomplete metadata.

## Scope

- Extend the existing activity GraphQL pull-request projection with the close timestamp needed for
  closed-without-merge statistics.
- Preserve the existing Dependabot counts and publish the three timestamps with the existing
  Dependabot pull-request metrics in canonical UTC/Z form in JSON and plain output.
- Make unavailable Dependabot statistics unavailable as one coherent metric when pull-request
  collection fails.
- Retain the security report's `critical`, `high`, `medium`, `low`, and `other` Dependabot alert
  counts, and add an oldest-created timestamp for each category in repository and summary data.
- Render the available security severity-age metrics in canonical UTC/Z form in JSON and plain
  output without adding API requests, while treating malformed required alert timestamps as
  recoverable unavailable data.
- Retain total workflow failure metrics and add branch-category counts and failure detail for
  default, non-default, and unknown branches, including clean zero-valued categories, canonical
  UTC/Z workflow completion times, and a schema that requires and constrains that detail.

## Boundaries

- This does not change Dependabot classification, abandonment-notice detection, pull-request
  totals, or the activity command's collection window.
- The compact activity table remains a high-level summary; it need not add every Dependabot date.
- This does not add dates for code-scanning or secret-scanning alerts.
- This does not claim that every non-default branch run belongs to a pull request; it is reported
  accurately as a non-default-branch run, and missing or unusable branch metadata is kept in the
  distinct unknown-branch category.

## Verification

Add focused activity-processor and report-rendering coverage for each lifecycle timestamp,
including no matching Dependabot pull request for a category. Add focused security-processor and
report-rendering coverage for severity counts and oldest-alert timestamps, including an empty
severity category. Add workflow-health coverage for default- and non-default-branch failures,
then run the repository quality gates.
