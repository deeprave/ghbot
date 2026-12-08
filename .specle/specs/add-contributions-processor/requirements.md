# Requirements: Contributions processor

## Introduction

Maintainers also need a compact repository contributor directory: who has contributed, how many
contributions GitHub attributes to them, and whether each account is a user or bot. This is
distinct from detailed contributor statistics because it is identity-oriented, compact, and
appropriate for inclusion in combined reporting.

## Requirements

### Requirement 1: Provide a combinable contributions report

**User Story:** As a maintainer, I want a concise per-repository contributor summary in standalone
and combined scans.

#### Acceptance Criteria

1. THE CLI SHALL provide a `contributions` report backed by a dedicated repository processor using
   the existing selection, authentication, concurrency, partial-result, and exit-code behaviour.
2. THE mode SHALL participate in `combo` through the established discovered-mode contract.
3. THE report SHALL support the established plain, table, and JSON output formats and `--output`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report compact contributor identities and totals

**User Story:** As a maintainer, I want to compare contributor activity and automation accounts
without retrieving individual commit histories.

#### Acceptance Criteria

1. FOR every contributor returned by GitHub, THE report SHALL include its login.
2. THE report SHALL include GitHub’s contributor count for that login.
3. THE report SHALL classify each contributor as `user` or `bot`, using GitHub’s account type and
   the project’s established bot-login rule.
4. THE report SHALL retain users and bots as separate explicit entries; it SHALL NOT exclude bots
   or combine their counts.

### Requirement 3: Preserve accurate availability semantics

**User Story:** As a maintainer, I need inaccessible contributor information to remain visible as
missing data rather than appearing as no contributors.

#### Acceptance Criteria

1. WHEN GitHub returns an empty contributor collection, THE report SHALL represent a fetched-empty
   collection.
2. WHEN the endpoint is unavailable or returns a recoverable API error, THE processor SHALL mark
   only contributions data unavailable and return a partial result when other reportable data
   exists.
3. THE processor SHALL re-raise fatal and rate-limit errors unchanged.

## Boundaries

- The processor is read-only and does not retrieve individual commits or weekly code churn.
- The report derives its records only from GitHub’s repository contributors listing.
- Account classification is limited to the reported `user` or `bot` categories.
