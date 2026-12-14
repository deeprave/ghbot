# Add release processor

## Outcome

Add a combinable `release` processor that inventories every GitHub release with its tag, optional
title, timestamps, draft/prerelease state, and author login. Verbose plain output also includes a
release message when GitHub supplies one.

## Scope

- Paginated GitHub release retrieval, retaining drafts and prereleases where access permits.
- Plain, table, JSON, output-file, combo, and versioned-schema integration.
- Global verbose-option propagation for release-message display in plain output only.
- Existing partial-result and fatal-error conventions.

## Boundaries

- `tag_name` is the release’s selected Git tag; `name` is an optional human-facing title.
- It does not report tag-only refs, release assets, download metrics, or release bodies in normal
  table/JSON output. A release body is displayed only as an optional verbose plain-text message.

## Verification

Unit tests will cover nullable titles/authors/publication times, draft and prerelease retention,
pagination, fetched-empty/unavailable outcomes, complete fatal propagation, rendering (including
verbose messages), combo composition, and schema validation.
