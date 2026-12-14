# Requirements: Release processor

## Introduction

Existing release-drift reporting only considers the latest stable release. Maintainers need a
complete repository release inventory, including drafts and prereleases.

## Glossary

- **Tag name**: The Git tag selected for a release.
- **Release name**: GitHub’s optional human-facing title for a release. It may be absent or differ
  from the tag name.

## Requirements

### Requirement 1: Provide a combinable release report

**User Story:** As a maintainer, I want to inspect all GitHub releases in standalone and combined
repository scans.

#### Acceptance Criteria

1. THE CLI SHALL provide a `release` report using existing repository selection, authentication,
   concurrency, partial-result, and exit-code behaviour.
2. THE report SHALL participate in `combo` through the discovered-mode contract.
3. THE report SHALL support the established plain, table, and JSON output formats and `--output`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report release metadata

**User Story:** As a maintainer, I want release identity, lifecycle, and authorship facts.

#### Acceptance Criteria

1. FOR every GitHub release returned by the repository, THE report SHALL include `tag_name`,
   nullable `name`, `created_at`, nullable `published_at`, `draft`, `prerelease`, and nullable
   `author.login` in its human-readable and JSON report representations.
2. THE report SHALL retain drafts and prereleases rather than filtering them.
3. THE report SHALL preserve `tag_name` and `name` as distinct fields.
4. WHEN the global `--verbose` option is active and a release has a non-empty GitHub release
   message, THE plain human-readable report SHALL include that message for the release. The
   message SHALL remain outside the normal JSON and table contracts.

### Requirement 3: Preserve accurate availability semantics

**User Story:** As a maintainer, I need unavailable release data to remain visible.

#### Acceptance Criteria

1. An empty returned release collection SHALL be represented as fetched-empty data.
2. Recoverable retrieval failures SHALL mark only release data unavailable and preserve a partial
   result where possible.
3. Fatal and rate-limit errors SHALL propagate unchanged.

## Boundaries

- The report uses GitHub release records only; ordinary tags without releases belong to the tag
  report.
- It does not report release assets, downloads, or commit comparisons. A returned release body is
  used only as the optional verbose plain-text message.
