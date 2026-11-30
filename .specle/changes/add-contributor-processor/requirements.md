# Requirements: Contributor statistics processor

## Introduction

ghbot reports a contributor count in activity mode, but it cannot show how each commit author has
contributed over time or how much code they added and deleted. Maintainers need a read-only,
per-repository contribution history that retains anonymous commit authors rather than silently
discarding them.

## Glossary

- **Anonymous contributor**: A contributor-statistics entry whose GitHub `author` object or
  `author.login` is absent. It is reported with `login: null`.
- **Weekly contribution**: A GitHub contributor-statistics week containing its end timestamp,
  additions, deletions, and commit count.

## Requirements

### Requirement 1: Provide standalone contributor statistics

**User Story:** As a maintainer, I want per-author commit and code-change statistics for each
repository.

#### Acceptance Criteria

1. THE CLI SHALL provide a standalone `contributor` report backed by a dedicated repository
   processor using the existing selection, authentication, concurrency, partial-result, and
   exit-code behaviour.
2. THE report SHALL support the established plain and JSON output formats and `--output`.
3. THE report SHALL NOT participate in `combo`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Preserve contributor-statistics detail

**User Story:** As a maintainer, I want to inspect every commit author’s total and weekly work.

#### Acceptance Criteria

1. FOR every contributor-statistics entry returned by GitHub, THE report SHALL include the
   author login, using `null` for an anonymous author.
2. THE report SHALL include each author’s total commit count.
3. THE report SHALL include an array of weekly contributions, each with the week-end timestamp,
   additions, deletions, and commit count.
4. THE report SHALL preserve anonymous contributor entries and SHALL NOT merge, omit, or invent
   identities for them.

### Requirement 3: Preserve accurate availability semantics

**User Story:** As a maintainer, I need GitHub contributor-statistics unavailability to be
visible rather than presented as an empty contribution history.

#### Acceptance Criteria

1. WHEN GitHub returns an empty contributor-statistics collection, THE report SHALL represent a
   fetched-empty collection.
2. WHEN the endpoint is unavailable or returns a recoverable API error, THE processor SHALL mark
   only contributor-statistics data unavailable and return a partial result when other reportable
   data exists.
3. THE processor SHALL re-raise fatal and rate-limit errors unchanged.

## Boundaries

- The processor is read-only and does not identify, enrich, or resolve anonymous authors.
- It reports GitHub’s contributor-statistics data; it does not reconstruct history by walking
  commits or pull requests.
- It does not participate in `combo`; consumers use the standalone report or its JSON output.
