# Requirements: Actions lock health processor

## Introduction

GitHub Actions workflow dependency lockfiles record the exact commits selected for action
dependencies, including transitive dependencies. They provide an important supply-chain health
signal, but ghbot does not currently expose whether a repository has an actionable lockfile or what
it contains.

## Glossary

- **Actions lockfile**: The versioned YAML file `.github/workflows/actions.lock` generated and
  maintained by GitHub’s `gh actions-lock` extension.
- **Onboarded workflow**: A workflow with an entry in the lockfile’s `workflows` mapping.
- **Locked dependency**: An action dependency keyed by owner/repository and reference, with a
  resolved commit recorded by the lockfile.

## Requirements

### Requirement 1: Provide an Actions lock health report

**User Story:** As a maintainer, I want to identify repositories with no Actions lockfile, an
invalid lockfile, or an inventory of locked action dependencies.

#### Acceptance Criteria

1. THE CLI SHALL provide a standalone `actions` report using existing repository selection,
   authentication, concurrency, partial-result, and exit-code behaviour.
2. THE report SHALL support the established plain and JSON output formats and `--output`.
3. THE report SHALL NOT participate in `combo`.
4. THE JSON report SHALL have a packaged versioned schema available through `ghbot --schema`.

### Requirement 2: Report lockfile health and inventory safely

**User Story:** As a maintainer, I want concise lockfile-health information without retrieving or
executing workflow code.

#### Acceptance Criteria

1. THE processor SHALL inspect `.github/workflows/actions.lock` on the repository’s default
   branch through GitHub’s read-only content API.
2. THE report SHALL distinguish an absent lockfile, a valid supported lockfile, an invalid or
   unsupported lockfile, and unavailable repository content.
3. FOR a valid lockfile, THE report SHALL include its schema version, onboarded workflow paths,
   and each locked dependency’s key, original reference, resolved commit, and available repository
   identity metadata.
4. THE report SHALL provide summary counts for onboarded workflows and unique locked dependencies.
5. THE report SHALL NOT expose workflow source, tokens, secret values, or action code.

### Requirement 3: State evidence limits honestly

**User Story:** As a maintainer, I need to know what the report proves and what it does not.

#### Acceptance Criteria

1. THE report SHALL describe a valid lockfile as recorded lock data, not as proof that it is
   current, trusted, complete, or enforced.
2. THE report SHALL NOT run `gh actions-lock`, modify the lockfile, verify remote provenance, or
   claim coverage for reusable workflows, local actions, or container images beyond the lockfile’s
   own contents.
3. A malformed or unsupported lockfile SHALL be reported as an explicit health issue rather than
   silently treated as absent.

### Requirement 4: Preserve accurate availability semantics

**User Story:** As a maintainer, I need inaccessible repository content to remain visible as
missing data.

#### Acceptance Criteria

1. A missing lockfile SHALL be a valid `absent` result, not a fetch failure.
2. Recoverable content retrieval failures SHALL mark only Actions lock data unavailable and
   preserve a partial result where possible.
3. Fatal and rate-limit errors SHALL propagate unchanged.

## Boundaries

- The processor consumes repository content; GitHub offers no dedicated Actions-lock REST API.
- It does not install, invoke, or depend on the `gh actions-lock` extension.
- It does not assess whether actions are safe, whether a lockfile is stale, or whether every
  workflow dependency is covered; those require extension verification or workflow-source analysis.
