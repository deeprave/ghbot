# Technical Design: Release ghbot 1.3.0

## Overview

Prepare the release without changing emitted report data. Correct the versioned schema resource
model so `1.0` keeps the contract published with v1.2.0 and `1.1` describes the additive activity
and security fields merged afterwards. Set the package version and release notes in the same
change.

Affected capabilities: **MODIFIED** packaged schema discovery and report-schema compatibility.
No current `.specle/capability/` record exists to update.

## Architecture

```text
v1.2.0 tag
  ├─ activity/1.0.json ─┐
  └─ security/1.0.json ─┴─ retained immutable resources

current report output
  ├─ activity additions ─┐
  └─ security additions ─┴─ activity/1.1.json + security/1.1.json

ghbot.schemas
  report name ────────────────> current schema ID (activity/security: 1.1)
  canonical schema ID ────────> any packaged historic or current resource
  schema_entries() ───────────> every installed report-name / schema-ID pair
```

The release workflow updates `pyproject.toml`, then regenerates `uv.lock` with `uv lock` so the
root package record reflects 1.3.0.

## Schema registry and data

Split the registry's current-report mapping from its complete resource mapping:

- The current mapping keeps one schema ID per report. `activity` and `security` map to 1.1; other
  reports remain 1.0.
- The complete resource mapping includes both 1.0 and 1.1 IDs for activity and security, allowing
  `schema_for_id()` to load every packaged resource.
- `current_schema_id()` and `current_schema()` use only the current mapping.
- `schema_entries()` and `schema_ids()` enumerate all installed resources in deterministic report
  and version order. Activity/security therefore appear once for each supported version in CLI
  list output, with the report name paired to each distinct canonical ID.

Copy the v1.2.0 activity and security resource contents back into their 1.0 paths. Copy the
current expanded contracts into 1.1 paths, changing only `$id`; the activity resource contains
Dependabot lifecycle timestamp fields and workflow branch groups, while security contains the
oldest Dependabot alert timestamp map. Other report resources remain unchanged.

## Output and documentation

Add a brief 1.3.0 changelog entry before 1.2.0 with only user-visible changes:

- Dependabot pull-request lifecycle dates in activity reports.
- Oldest Dependabot alert age by severity in security reports.
- Default, non-default, and unknown workflow-failure groups.

Update the JSON-schema documentation to list current 1.1 activity/security IDs, explain that
`--schema --list` includes retained versions, and show that `--schema <report>` chooses the current
version whereas `--id` selects an exact version.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Unknown report name | Preserve `ValueError` / CLI usage error behaviour. |
| Unknown canonical ID | Preserve `ValueError` / CLI usage error behaviour. |
| Missing or invalid packaged resource | Preserve `SchemaPackageError` naming the requested ID. |
| Historical 1.0 lookup | Return the retained v1.2.0 contract, not the 1.1 current contract. |

## Test strategy

- Assert exact version and generated-lock consistency.
- Compare retained activity/security 1.0 resources with the v1.2.0 contracts and assert the
  current 1.1 IDs validate real current output.
- Verify report-name resolution, historic/current canonical-ID resolution, deterministic
  all-version registry and CLI listings, and unknown-ID handling.
- Update distribution tests to require every shipped resource in both wheels and source archives.
- Run `uv run pytest -v -Werror -Walways`, `uv run ruff check`, `uv run ty check src/`, and
  `uv run ruff format --check`.
