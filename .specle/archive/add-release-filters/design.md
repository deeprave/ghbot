# Design: Release filters

## Overview and flow

The `release` and `combo` commands expose `--prerelease`, `--limit N` and `--last`. The combo
command forwards these values only to the release mode using its existing mode-options mapping;
general option forwarding remains independent future work.

```text
CLI options -> release processor -> paginated GitHub releases -> filter -> limit -> reports
```

Filter per repository before applying the limit, preserving the order supplied by GitHub. `--last`
is equivalent to `--limit 1` and selects the first eligible result in that order. Do not assume
that this is the highest semantic version. Continue fetching enough pages to find the requested
number after filtering; avoid unnecessary further retrieval once that number is found, provided
iterator cleanup and existing error handling remain correct. With no limit, exhaust pagination.
Retain draft behaviour, and retain the original item alongside each selected projection so verbose
messages remain aligned.

## Options and errors

- `--prerelease` includes stable and prerelease entries; omission excludes prereleases.
- `--limit` accepts a positive integer; absence means unlimited.
- Supplying `--last` with `--limit` is a usage error, avoiding ambiguous precedence.
- Validate before repository processing. Preserve existing partial/fatal GitHub error behaviour.

These are proposed validation choices for build alignment. No result keys or JSON schema change
is needed: filtering changes the selected rows, not their shape.

## Capability impact

The release inventory capability records default prerelease exclusion and opt-in inclusion,
per-repository limits and `--last`, preserving its other requirements and scenarios. The capability
was updated in this change at the user's request.

## Verification

Adapt existing behaviour tests for mixed release types, limits across pages, multiple repositories,
verbose message alignment, CLI errors and combo forwarding. Verify existing rendering and schema
coverage and run the project gates through `uv run`.
