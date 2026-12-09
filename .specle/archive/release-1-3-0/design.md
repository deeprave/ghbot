# Technical Design: Release ghbot 1.3.0

## Overview

Prepare the release without changing emitted report data. Correct the versioned schema resource
model so activity and security `1.1` resources describe the additive fields merged afterwards.
Only current resources are installed. Set the package version and release notes in the same change.

Affected capabilities: **MODIFIED** packaged schema discovery and report-schema compatibility.
No current `.specle/capability/` record exists to update.

## Architecture

```text
current report output
  ├─ activity additions ─┐
  └─ security additions ─┴─ activity/1.1.json + security/1.1.json

ghbot.schemas
  report name ────────────────> current schema ID (activity/security: 1.1)
  canonical schema ID ────────> installed current resource
  schema_entries() ───────────> one installed name / schema-ID pair per report
```

The release workflow updates `pyproject.toml`, then regenerates `uv.lock` with `uv lock` so the
root package record reflects 1.3.0.

## Schema registry and data

Use one current-resource registry:

- The current mapping keeps one schema ID per report. `activity` and `security` map to 1.1; other
  reports remain 1.0.
- Canonical-ID lookup, `current_schema_id()`, and `current_schema()` resolve only that mapping.
- `schema_entries()` and `schema_ids()` enumerate the current installed resources in deterministic
  report order.

Replace activity and security 1.0 files with expanded 1.1 contracts. The activity resource
contains Dependabot lifecycle timestamp fields and workflow branch groups, while security contains
the oldest Dependabot alert timestamp map. Other report resources remain unchanged.

## Output and documentation

Add a brief 1.3.0 changelog entry before 1.2.0 with only user-visible changes:

- Dependabot pull-request lifecycle dates in activity reports.
- Oldest Dependabot alert age by severity in security reports.
- Default, non-default, and unknown workflow-failure groups.

Update the JSON-schema documentation to list current 1.1 activity/security IDs, explain that
installed schemas describe current output, and show that `--schema <report>` or `--id` selects a
current installed schema.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Unknown report name | Preserve `ValueError` / CLI usage error behaviour. |
| Unknown canonical ID | Preserve `ValueError` / CLI usage error behaviour. |
| Missing or invalid packaged resource | Preserve `SchemaPackageError` naming the requested ID. |
| Obsolete activity/security 1.0 lookup | Preserve `ValueError` / CLI usage error behaviour. |

## Test strategy

- Assert exact version and generated-lock consistency.
- Assert current activity/security 1.1 IDs validate real current output.
- Verify report-name resolution, current canonical-ID resolution, deterministic current-resource
  registry and CLI listings, and unknown-ID handling.
- Update distribution tests to require every installed resource in both wheels and source archives.
- Run `uv run pytest -v -Werror -Walways`, `uv run ruff check`, `uv run ty check src/`, and
  `uv run ruff format --check`.
