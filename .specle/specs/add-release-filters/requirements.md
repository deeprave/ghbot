# Requirements: Release filters

## Introduction

The release report currently inventories stable releases, prereleases and drafts. Operators
usually need stable releases and a concise recent selection, without losing the ability to
include prereleases explicitly.

## Requirements

### Requirement 1: Select release types

1. The release report SHALL exclude prereleases by default.
2. `--prerelease` SHALL include prereleases as well as otherwise eligible releases.
3. Existing draft handling SHALL remain unchanged except where the prerelease filter applies.

### Requirement 2: Limit selected releases

1. `--limit N` SHALL limit the number of matching releases per repository to N.
2. `--last` SHALL select the same results as `--limit 1`.
3. The prerelease filter SHALL be applied before the limit, including across paginated results.
4. Without a limit, the report SHALL include all matching releases.
5. Release summaries, verbose messages and plain, table and JSON output SHALL reflect the same
   selected releases.

### Requirement 3: Preserve integration

1. The `combo` release report SHALL follow the same default prerelease filtering.
2. The release report SHALL retain its existing result structure, error handling and schema
   unless a separate contract change is explicitly justified.
3. CLI help and relevant user documentation SHALL describe the filtering and limiting options.

## Open design decisions

- Define valid limit values and behaviour when `--last` and `--limit` are both supplied.
- Confirm the ordering that identifies the last release and document it.
- Decide how release-specific options are exposed through combo without depending on the queued
  general argument-forwarding change.
