# Requirements: Tag processor

## Introduction

Repositories may have tags without GitHub releases. Maintainers need a compact inventory of those
refs and their commit identities in standalone and combined scans.

## Requirements

### Requirement 1: Provide a combinable tag report

**User Story:** As a maintainer, I want to inspect repository tags without confusing them with
GitHub releases.

#### Acceptance Criteria

1. THE CLI SHALL provide a `tag` report using existing repository selection, authentication,
   concurrency, partial-result, and exit-code behaviour.
2. THE report SHALL participate in `combo` through the discovered-mode contract.
3. THE report SHALL support the established plain, table, and JSON output formats and `--output`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report tag identities

**User Story:** As a maintainer, I want each tag associated with its underlying commit.

#### Acceptance Criteria

1. FOR every returned tag, THE report SHALL include its name and target commit SHA.
2. THE processor SHALL resolve lightweight and annotated tags to their underlying commit SHA.
3. THE report SHALL keep tags separate from GitHub releases; it SHALL NOT infer release metadata.

### Requirement 3: Preserve accurate availability semantics

**User Story:** As a maintainer, I need unavailable tag information to remain visible.

#### Acceptance Criteria

1. An empty returned tag collection SHALL be represented as fetched-empty data.
2. Recoverable retrieval failures SHALL mark only tag data unavailable and preserve a partial
   result where possible.
3. Fatal and rate-limit errors SHALL propagate unchanged.

## Boundaries

- The report is read-only.
- It reports only tag name and resolved commit SHA, not tag messages, tagger identity, release
  content, or individual commits.
