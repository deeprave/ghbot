# Requirements: Release ghbot 1.3.0

## Introduction

ghbot 1.3.0 packages the user-visible reporting improvements merged after the `v1.2.0` tag. Its
schema resources must accurately describe the current additive activity and security contracts.

## Requirements

### Requirement 1: Publish coherent 1.3.0 release metadata

**User Story:** As a package consumer, I want the installed metadata to identify the release I am
using, so that dependency tools and the CLI report the correct version.

#### Acceptance Criteria

1. THE project version in `pyproject.toml` SHALL be `1.3.0`.
2. Generated package metadata SHALL be reconciled with the project version without manually
   editing generated lock data.

### Requirement 2: Document user-visible changes since v1.2.0

**User Story:** As a maintainer upgrading from v1.2.0, I want a brief release note describing the
new reporting information, so that I can understand what has changed.

#### Acceptance Criteria

1. `CHANGELOG.md` SHALL add a concise `1.3.0` section ahead of `1.2.0`.
2. The section SHALL mention Dependabot pull-request lifecycle dates, oldest Dependabot alerts by
   severity, and branch-separated workflow failure reporting.
3. The section SHALL not describe internal Specle migration or review-process changes as
   user-facing release content.

### Requirement 3: Publish current schema contracts

**User Story:** As a schema consumer, I want installed schemas to describe current report output,
so that the available contract always validates the data ghbot emits.

#### Acceptance Criteria

1. The activity and security 1.0 schema resources SHALL be replaced by current 1.1 resources.
2. Every schema unaffected since `v1.2.0` SHALL retain its current 1.0 identifier and
   resource.
3. The package SHALL not retain or publish obsolete activity or security 1.0 resources.

### Requirement 4: Publish accurate current activity and security schemas

**User Story:** As a schema consumer, I want current report selectors to provide schemas that
validate the fields ghbot now emits, so that I can validate current JSON reports correctly.

#### Acceptance Criteria

1. THE activity schema SHALL publish `ghbot://schemas/activity/1.1.json` and describe the
   Dependabot lifecycle timestamps and default/non-default/unknown workflow failure branches.
2. THE security schema SHALL publish `ghbot://schemas/security/1.1.json` and describe the oldest
   Dependabot-alert timestamp map by severity in repository and summary results.
3. Report-name lookup for `activity` and `security` SHALL return their 1.1 schemas.
4. Canonical-ID lookup SHALL load current activity and security 1.1 schemas.
5. `--schema --list` SHALL enumerate every installed name-and-ID pair exactly once.
6. Packaged wheel and source distributions SHALL include every current schema resource.

### Requirement 5: Document schema-version selection

**User Story:** As a schema consumer, I want documentation that explains why activity and security
now use 1.1, so that I can select compatible schema identifiers deliberately.

#### Acceptance Criteria

1. Schema documentation SHALL identify activity and security 1.1 as the current resources.
2. Documentation SHALL state that additive report fields increment the schema minor version and
   that installed schema resources describe current report output only.

## Boundaries

- 1.3.0 does not alter report output solely to avoid schema versioning.
- The release does not introduce a combined-report envelope schema.
