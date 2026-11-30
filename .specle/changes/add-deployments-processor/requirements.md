# Requirements: Deployments processor

## Introduction

ghbot has no repository deployment inventory or concise environment-health view. Maintainers need
to see deployment history and the latest deployment status for each environment without inspecting
every deployment manually.

## Glossary

- **Latest deployment for an environment**: The deployment with the most recent deployment
  `created_at` for that environment.
- **Latest status**: The most recently created status attached to an environment’s latest
  deployment.

## Requirements

### Requirement 1: Provide a deployment report

**User Story:** As a maintainer, I want to inspect deployments and current environment status for
each selected repository.

#### Acceptance Criteria

1. THE CLI SHALL provide a standalone `deployments` report using existing repository selection,
   authentication, concurrency, partial-result, and exit-code behaviour.
2. THE report SHALL support the established plain, table, and JSON output formats and `--output`.
3. THE report SHALL NOT participate in `combo`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report deployment history

**User Story:** As a maintainer, I want an accurate deployment inventory.

#### Acceptance Criteria

1. FOR every deployment returned by GitHub, THE report SHALL include `id`, `ref`, `environment`,
   `created_at`, `updated_at`, and nullable `creator.login`.
2. THE processor SHALL paginate all deployments.
3. THE report SHALL preserve deployment environments as returned and SHALL NOT merge or normalise
   their names.

### Requirement 3: Report latest environment status efficiently

**User Story:** As a maintainer, I want the current status of the latest deployment to every
environment.

#### Acceptance Criteria

1. FOR each environment represented by deployment history, THE report SHALL identify its latest
   deployment by deployment `created_at`.
2. FOR that deployment, THE report SHALL include the latest deployment status `state` and
   `created_at`, when GitHub has returned a status.
3. THE report SHALL preserve GitHub status values verbatim, including `pending`, `success`,
   `failure`, `error`, `inactive`, and future values.
4. The processor SHALL request deployment statuses only for the one latest deployment per
   environment, not every historical deployment.
5. WHEN a latest deployment has no returned statuses, THE report SHALL represent the status as
   fetched-empty rather than a failure or inferred pending state.

### Requirement 4: Preserve accurate availability semantics

**User Story:** As a maintainer, I need inaccessible deployment data or individual environment
status data to remain visible.

#### Acceptance Criteria

1. An empty returned deployment collection SHALL be represented as fetched-empty data.
2. A recoverable deployment-list failure SHALL mark deployment data unavailable.
3. A recoverable status failure for one environment SHALL retain deployment history and mark only
   that environment’s latest-status data unavailable.
4. Fatal and rate-limit errors SHALL propagate unchanged.

## Boundaries

- The report is read-only and does not create, update, or delete deployments or statuses.
- “Latest” refers to the newest deployment record for an environment, not the most recently
  updated historical status across all deployments.
- It excludes deployment payloads, descriptions, log URLs, target URLs, and status history.
