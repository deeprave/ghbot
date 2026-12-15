# Requirements: Combine repository command input

## Introduction

Explicit repositories are currently supplied either directly through `--repo` or indirectly
through a separate `--repos FILE` option. A uniform `--repo` form is simpler to remember and can
support reusable files and pipelines without a second global option. The repository input must
also coexist safely with multi-report selection, which may independently use standard input.

## Glossary

- **direct repository entry**: A bare `repo` or qualified `owner/repo` value supplied to
  `--repo`.
- **repository-list entry**: A `--repo` value prefixed with `@`; `@path` names a file and `@-`
  denotes standard input.
- **explicit selection mode**: The established discovery mode that validates only supplied
  repositories instead of listing owner repositories.

## Requirements

### Requirement 1: Consolidate repository input under `--repo`

**User Story:** As an operator, I want one repository-selection option for direct values, files,
and pipelines, so that targeted scans are easier to compose.

#### Acceptance Criteria

1. The global repeatable `--repo` option SHALL accept direct repository entries, `@path`, and
   `@-` values.
2. `--repo @path` SHALL read a UTF-8 repository-list file; `--repo @-` SHALL read the list from
   standard input.
3. Repository-list content SHALL retain current semantics: comma or line-separated entries;
   ignored blank entries; and ignored lines whose first non-whitespace character is `#`.
4. The CLI SHALL remove `--repos` and reject it as an unknown option.
5. CLI help and README documentation SHALL describe only the unified `--repo` interface.

### Requirement 2: Preserve explicit repository semantics

**User Story:** As an operator, I want the input spelling to change without changing which
repositories ghbot selects or how it reports unavailability.

#### Acceptance Criteria

1. Direct and expanded list entries SHALL support the existing bare and qualified forms.
2. Bare entries SHALL expand across configured owners in configured-owner order and fail clearly
   when no owner is available.
3. Sources SHALL compose in command-line occurrence order; a list expands at the position of its
   corresponding `--repo` argument.
4. Candidate repositories SHALL retain the existing case-insensitive deduplication, first-spelling
   preservation, and duplicate warning behaviour across every source.
5. Any explicit entry SHALL retain established explicit-selection discovery, validation,
   unavailable-repository, archive-filtering, and exit-code behaviour.

### Requirement 3: Handle input errors before a scan

**User Story:** As an operator, I want invalid repository inputs to fail clearly before ghbot
authenticates or scans, so that automation can correct command construction safely.

#### Acceptance Criteria

1. An unreadable or undecodable `@path`, an unavailable standard-input stream, or an input source
   producing no repository entries SHALL raise an actionable usage error.
2. A literal `@` with no following path and any invalid expanded repository entry SHALL raise an
   actionable usage error.
3. All repository source parsing and validation SHALL complete before authentication or repository
   scanning begins.
4. Repeated `--repo @-` SHALL raise a clear usage error because standard input can be consumed
   only once.

### Requirement 4: Reserve standard input for one selector

**User Story:** As an operator, I want a clear failure when two selection mechanisms both request
standard input, so that one list cannot be accidentally consumed as the other.

#### Acceptance Criteria

1. When the multi-report invocation supports an `@-` report-list argument, an invocation using
   both that argument and `--repo @-` SHALL be rejected with a clear usage error before either
   input is read.
2. The diagnostic SHALL explain that standard input can supply either repositories or report
   names, but not both in one invocation.
3. File-backed repository and report lists MAY be combined because they do not contend for
   standard input.

## Boundaries

- `@` is an input-source marker only for `--repo`; it is not part of the repository name grammar.
- This change does not add comments, quoting, configuration directives, or report names to
  repository-list content.
- The stdin collision requirement is a cross-feature compatibility rule for
  `add-multi-reports`, not a requirement that either change be delivered first.
