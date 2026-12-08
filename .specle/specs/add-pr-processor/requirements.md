# Requirements: Pull-request processor

## Introduction

The issues and activity reports expose selected pull-request counts and signals, but maintainers
cannot obtain a filterable inventory of pull requests with their lifecycle, review, labels,
assignment, and mergeability state.

## Glossary

- **Mergeable state**: GitHub’s current mergeability-status value. It may be temporarily unknown
  while GitHub calculates it.
- **Requested reviewer**: A currently requested user or team reviewer, not a reviewer who has
  already submitted a review.

## Requirements

### Requirement 1: Provide a configurable pull-request report

**User Story:** As a maintainer, I want to list repository pull requests using GitHub-compatible
filters and ordering.

#### Acceptance Criteria

1. THE CLI SHALL provide a standalone `pr` report using existing repository selection,
   authentication, concurrency, partial-result, and exit-code behaviour.
2. THE command SHALL accept `--state` with `open`, `closed`, or `all`, defaulting to `open`.
3. THE command SHALL accept `--sort`, `--direction`, and `--per-page`, defaulting to `created`,
   `desc`, and `100` respectively.
4. THE command SHALL validate option values against GitHub’s supported pull-request-listing
   values and a page size from 1 through 100.
5. THE report SHALL support the established plain, table, and JSON output formats and `--output`.
6. THE report SHALL NOT participate in `combo`.
7. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report requested pull-request facts

**User Story:** As a maintainer, I want sufficient pull-request context to triage work without
opening every item in GitHub.

#### Acceptance Criteria

1. FOR every selected pull request, THE report SHALL include its number, state, title, nullable
   author login, `created_at`, `updated_at`, nullable `closed_at`, nullable `merged_at`, and
   boolean `draft` status.
2. THE report SHALL include nullable mergeable state without treating GitHub’s temporary unknown
   state as a failed request.
3. THE report SHALL include arrays of label names, requested reviewer identifiers, and assignee
   logins.
4. Requested reviewer identifiers SHALL distinguish user logins from teams without exposing
   unrelated reviewer or review-history data.

### Requirement 3: Preserve bounded, resilient collection

**User Story:** As a maintainer, I need complete results for the selected listing criteria without
silently hiding API failures.

#### Acceptance Criteria

1. THE processor SHALL paginate all pull requests selected by its options.
2. THE processor SHALL retrieve mergeability and requested-reviewer data through a bounded,
   documented strategy that avoids unbounded parallel per-pull-request requests.
3. Recoverable retrieval failures SHALL identify the affected pull-request data and preserve
   reportable records as partial results where possible.
4. Fatal and rate-limit errors SHALL propagate unchanged.

## Boundaries

- The report is read-only and does not submit reviews, merge pull requests, or alter labels or
  assignments.
- It reports current requested reviewers, not review history or reviewer decisions.
- It excludes `combo` because selectable listing options and potentially detailed per-PR data do
  not fit a compact combined report.
