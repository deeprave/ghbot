# Requirements: Workflows processor

## Introduction

ghbot reports workflow-run health but not the workflow definitions registered for a repository.
Maintainers need a compact inventory of workflows and their lifecycle state.

## Requirements

### Requirement 1: Provide a workflow inventory report

**User Story:** As a maintainer, I want to inspect the GitHub Actions workflows configured for each
repository.

#### Acceptance Criteria

1. THE CLI SHALL provide a standalone `workflows` report using existing repository selection,
   authentication, concurrency, partial-result, and exit-code behaviour.
2. THE report SHALL support the established plain, table, and JSON output formats and `--output`.
3. THE report SHALL NOT participate in `combo`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report workflow metadata

**User Story:** As a maintainer, I want the identity and enabled state of every registered
workflow.

#### Acceptance Criteria

1. FOR every workflow returned by GitHub, THE report SHALL include `id`, `name`, `path`, `state`,
   `created_at`, and `updated_at`.
2. THE report SHALL retain every GitHub workflow state verbatim, including `active`,
   `disabled_manually`, `disabled_inactivity`, and future state values.
3. THE report SHALL paginate all registered workflows.

### Requirement 3: Preserve accurate availability semantics

**User Story:** As a maintainer, I need unavailable workflow inventory data to remain visible.

#### Acceptance Criteria

1. An empty returned workflow collection SHALL be represented as fetched-empty data.
2. Recoverable retrieval failures SHALL mark only workflow-inventory data unavailable and preserve
   a partial result where possible.
3. Fatal and rate-limit errors SHALL propagate unchanged.

## Boundaries

- This report inventories configured workflows; it does not report workflow runs, job logs,
  triggers, YAML contents, or Actions permissions.
- It is intentionally separate from the activity report’s bounded workflow-run health metrics.
- The report is read-only and excluded from `combo` because it is a detailed inventory.
