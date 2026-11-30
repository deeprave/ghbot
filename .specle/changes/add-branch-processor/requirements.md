# Requirements: Branch processor

## Introduction

Maintainers need a report of branches that currently exist, their protection status, and the most
recent commit associated with each branch. GitHub does not retain branch-creation metadata, so the
report must not misrepresent head-commit data as branch creation data.

## Requirements

### Requirement 1: Provide a combinable branch report

**User Story:** As a maintainer, I want to inspect the current branches in each selected
repository.

#### Acceptance Criteria

1. THE CLI SHALL provide a `branch` report using existing repository selection, authentication,
   concurrency, partial-result, and exit-code behaviour.
2. THE report SHALL participate in `combo` through the discovered-mode contract.
3. THE report SHALL support the established plain, table, and JSON output formats and `--output`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report current branch-head information accurately

**User Story:** As a maintainer, I want to identify protected branches and see their latest commit
context.

#### Acceptance Criteria

1. THE report SHALL list every branch currently returned by GitHub for the repository.
2. FOR each branch, THE report SHALL include its name and a boolean `protected` value.
3. FOR each branch, THE report SHALL include the head commit author and timestamp, explicitly
   labelled as head-commit information.
4. THE report SHALL NOT claim to report a branch creator or branch creation timestamp.

### Requirement 3: Preserve accurate availability semantics

**User Story:** As a maintainer, I need unavailable branch data to remain visible.

#### Acceptance Criteria

1. An empty returned branch collection SHALL be represented as fetched-empty data.
2. Recoverable branch retrieval failures SHALL mark only branch data unavailable and preserve a
   partial result where possible.
3. Fatal and rate-limit errors SHALL propagate unchanged.

## Boundaries

- “Open branches” means branches that exist at scan time; deleted branches have no reportable
  record.
- The report uses the head commit author and timestamp, not an inferred branch author or creation
  date.
- The report is read-only.
