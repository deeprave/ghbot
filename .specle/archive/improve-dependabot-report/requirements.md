# Requirements: Improve Dependabot activity reporting

## Introduction

The activity report already classifies Dependabot pull requests by lifecycle state, but counts
alone do not show whether open updates have become stale or when Dependabot last successfully
merged or abandoned an update. The security report already counts Dependabot alerts by severity,
but does not show how long the oldest alert of each severity has existed. Both reports need the
most relevant timestamps without changing existing count semantics.

## Glossary

- **Open Dependabot pull request**: An open pull request whose author is classified as
  Dependabot.
- **Merged Dependabot pull request**: A Dependabot pull request in GitHub's `MERGED` state.
- **Ignored Dependabot pull request**: A Dependabot pull request in GitHub's `CLOSED` state with
  no merge.
- **Dependabot alert severity**: One of the existing normalised categories: `critical`, `high`,
  `medium`, `low`, or `other`.
- **Default-branch workflow failure**: A failed completed workflow run whose `head_branch` equals
  the repository's configured default branch.
- **Non-default-branch workflow failure**: A failed completed workflow run whose `head_branch`
  does not equal the repository's configured default branch.
- **Unknown-branch workflow failure**: A failed completed workflow run whose `head_branch` is
  absent or unusable, so its branch category cannot be established.

## Requirements

### Requirement 1: Report meaningful Dependabot lifecycle timestamps

**User Story:** As a repository maintainer, I want Dependabot statistics to show the age and
recency of its pull-request outcomes, so that I can assess update maintenance beyond counts.

#### Acceptance Criteria

1. WHEN at least one Dependabot pull request is open, THE activity result SHALL include the
   earliest `created_at` among those pull requests.
2. WHEN at least one Dependabot pull request is merged, THE activity result SHALL include the
   latest `merged_at` among those pull requests.
3. WHEN at least one Dependabot pull request is closed without merging, THE activity result SHALL
   include the latest `closed_at` among those pull requests.
4. WHEN no Dependabot pull request exists for one of those lifecycle groups, THE corresponding
   timestamp SHALL be `null` while the existing counts remain zero or otherwise unchanged.
5. THE existing `open`, `merged`, and `ignored` Dependabot counts SHALL retain their current
   meanings and values.
6. All lifecycle timestamps added by this change SHALL be normalised to UTC and reported with a
   `Z` suffix.
7. WHEN a merged or closed Dependabot pull request lacks its state-required lifecycle timestamp,
   THE pull-request metrics SHALL be unavailable together rather than report a non-zero count with
   a null timestamp.

### Requirement 2: Preserve report and unavailable-data semantics

**User Story:** As a report consumer, I want the new dates to be available wherever Dependabot
activity is described, without mistaking unavailable data for an empty history.

#### Acceptance Criteria

1. THE JSON activity report SHALL include the three timestamps in each repository's existing
   `dependabot_pull_requests` value.
2. Plain activity output SHALL render the available lifecycle timestamps alongside the existing
   Dependabot counts in a readable form.
3. The activity table MAY remain limited to its existing Dependabot-open summary column.
4. WHEN pull-request collection is unavailable, THE Dependabot counts and all three timestamps
   SHALL be unavailable together, using the existing unavailable-data reporting convention.
5. The processor SHALL obtain `closed_at` from GitHub's pull-request data rather than deriving it
   from creation or update timestamps.

## Boundaries

- No change to Dependabot author classification or to non-Dependabot pull-request metrics.
- No additional per-pull-request API calls: the timestamps are collected as part of the existing
  paginated activity GraphQL query.

### Requirement 3: Report oldest Dependabot alerts by severity

**User Story:** As a repository maintainer, I want each Dependabot alert severity to show both its
count and the age of its oldest alert, so that I can prioritise remediation using impact and
duration.

#### Acceptance Criteria

1. THE security report SHALL retain the existing `dependabot_alerts_by_severity` counts for
   `critical`, `high`, `medium`, `low`, and `other`, including the existing normalisation of
   GitHub's `moderate` severity to `medium`.
2. THE per-repository security result SHALL publish
   `oldest_dependabot_alert_created_at_by_severity` with every severity key and either the
   earliest alert `created_at` for that severity or `null` when it has no alert.
3. THE security-report summary SHALL publish the same timestamp mapping, containing the earliest
   collected `created_at` across its repository results for each severity, or `null` when that
   severity has no alert.
4. WHEN Dependabot-alert collection is unavailable for any repository, the corresponding
   per-repository timestamp mapping and summary mapping SHALL follow the existing unavailable-data
   convention rather than claim an empty alert history.
5. JSON and plain security output SHALL include the severity counts and oldest-created timestamps;
   the compact table MAY remain count-focused.
6. The oldest-alert timestamps SHALL be derived from the existing paginated Dependabot-alert
   response and SHALL NOT add API requests.
7. WHEN a collected Dependabot alert has a missing or malformed `created_at`, its count and
   timestamp mapping SHALL be unavailable together using the existing recoverable
   unavailable-data convention.
8. All oldest-alert timestamps added by this change SHALL be normalised to UTC and reported with a
   `Z` suffix.

## Additional boundaries

- This change does not add severity dates for code-scanning or secret-scanning alerts.

### Requirement 4: Separate workflow failures by branch category

**User Story:** As a repository maintainer, I want workflow failures on the default branch to be
reported separately from non-default branch failures, so that I can prioritise failures affecting
the main development line.

#### Acceptance Criteria

1. THE activity workflow result SHALL retain its existing total failure count and existing
   failure-detail behaviour.
2. THE activity workflow result SHALL report failed completed runs separately for the default
   branch, non-default branches, and unknown branches, including a count, latest failure timestamp, and
   workflow-name breakdown for each category.
3. THE processor SHALL identify the default branch from existing repository activity data and
   classify each workflow run using GitHub's reported `head_branch`.
4. JSON and plain activity output SHALL expose the three failure categories clearly; the compact
   activity table MAY retain its current last-failure summary.
5. WHEN workflow data is unavailable, all branch-category metrics SHALL be unavailable together
   with the existing workflow health result.
6. The report SHALL describe the second category as non-default branches rather than asserting
   that every such run originated from a pull request.
7. The activity JSON schema SHALL require the branch-category mapping whenever workflow health is
   present and SHALL constrain each category's workflow breakdown to its documented name, count,
   and latest-failure fields.
8. Workflow completion timestamps used in the branch-category result SHALL be normalised to UTC
   and reported with a `Z` suffix.
