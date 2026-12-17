# Requirements: Multi-report selection

## Introduction

`combo` provides a useful fixed posture report, but operators sometimes need a focused selection:
for example, activity, settings, issues, and release information without security or drift. The
selection must be convenient for an interactive command, a reusable list file, and a pipeline,
while retaining ghbot's single repository-discovery pass.

## Glossary

- **Reportable mode**: A discovered built-in mode that supplies a collection-level report.
- **Report-list argument**: An argument beginning with `@`; `@path` reads names from a file and
  `@-` reads names from standard input.

## Requirements

### Requirement 1: Select reports explicitly

**User Story:** As an operator, I want to name the reports I need in one invocation, so that I can
produce a focused repository-maintenance report.

#### Acceptance Criteria

1. The CLI SHALL accept an ordered sequence of report names after the global options, such as
   `ghbot --repo owner/repo activity settings issues release`.
2. The invocation SHALL select every named reportable mode in the supplied order.
3. The CLI SHALL reject an unknown, non-reportable, duplicate, or otherwise invalid report name
   before authentication or repository scanning begins.
4. Existing single-report command invocation and the `combo` command SHALL remain supported and
   behaviourally unchanged.

### Requirement 2: Expand reusable report lists

**User Story:** As an operator or automation author, I want to supply report names from a file or
pipeline, so that I can reuse and generate selections without shell argument assembly.

#### Acceptance Criteria

1. An `@path` argument SHALL read UTF-8 text from the named file and expand all whitespace-
   separated report names at that argument position.
2. An `@-` argument SHALL read UTF-8 text from standard input and expand all whitespace-separated
   report names at that argument position.
3. File and standard-input names SHALL be validated by the same rules as direct names, including
   duplicate detection across all sources.
4. An unreadable or undecodable file, unavailable standard input, or expansion producing no
   report names SHALL produce a clear usage error before a scan begins.
5. When repository selection also supports `--repo @-`, an invocation requesting standard input
   for both repository and report lists SHALL fail before either list is read, explaining that
   standard input can supply only one selector. File-backed lists may be combined.

### Requirement 3: Collect and render the selected reports together

**User Story:** As a maintainer, I want one coherent result for my selected reports, so that I can
review a repository suite without repeating discovery and authentication work.

#### Acceptance Criteria

1. ghbot SHALL discover the selected repositories once and run every selected report processor
   for each repository within the existing bounded-concurrency model.
2. Plain and table output SHALL present labelled sections in selected-report order.
3. JSON output SHALL be an object keyed by the selected report names, each value retaining the
   standalone report's document shape.
4. Each selected section SHALL preserve its established unavailable, partial-result, rate-limit,
   and explicit-repository exit semantics.

### Requirement 4: Limit selection to meaningful report contracts

**User Story:** As an operator, I want errors for modes that cannot produce a combined report,
so that a successful command always yields the requested report sections.

#### Acceptance Criteria

1. A discovered mode with a collection-level report SHALL be selectable even when it has no
   `combine_key`; `settings` is therefore selectable.
2. A mode without a collection-level report SHALL be rejected with a diagnostic explaining that
   it cannot be included in a multi-report result.
3. The fixed `combo` command SHALL continue to select only its keyed modes in its established
   canonical order.

### Requirement 5: Route options to selected reports

1. Multi-report invocations SHALL accept options used by selected report processors.
2. An option SHALL apply to every selected processor that uses it; processors for which it is
   inapplicable SHALL ignore it without failing the invocation.
3. A common output format not supported by one report SHALL NOT prevent other reports from using
   it. That section SHALL use a supported human-readable format when needed.
4. An option used by none of the selected reports SHALL produce a clear diagnostic.

## Assumptions and boundaries

- Report-list content is a deliberately small whitespace-separated name format: no comments,
  quoting, or options are embedded in list files.
- General option forwarding for existing `combo` remains independently planned by
  `add-combo-arg-forwarding`.
- No combined schema is published: consumers validate each dynamically keyed section against its
  current standalone schema.
