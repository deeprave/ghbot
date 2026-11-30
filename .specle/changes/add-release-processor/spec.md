# Add release processor

## Outcome

Add a combinable `release` processor that inventories every GitHub release with its tag, optional
title, timestamps, draft/prerelease state, and author login.

## Scope

- Paginated GitHub release retrieval, retaining drafts and prereleases where access permits.
- Plain, table, JSON, output-file, combo, and versioned-schema integration.
- Existing partial-result and fatal-error conventions.

## Boundaries

- `tag_name` is the release’s selected Git tag; `name` is an optional human-facing title.
- It does not report tag-only refs, release assets, release bodies, or download metrics.

## Verification

Unit tests will cover nullable titles/authors/publication times, draft and prerelease retention,
pagination, fetched-empty/unavailable outcomes, rendering, combo composition, and schema
validation.
