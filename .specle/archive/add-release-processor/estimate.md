# Estimate: release processor

## T-shirt size

M

## Breakdown

- New production files: approximately 2: a `release` mode and its packaged JSON schema.
- Modified production files: approximately 3–5: mode discovery integration, schema registry and
  package data, plus user-facing command documentation where it enumerates reports.
- Modified test files: approximately 4–6: paginated retrieval and projection, empty and unavailable
  release collections, renderers, combo integration, CLI discovery, and schema validation.
- Estimated implementation tasks: 5–7.

## Key risks

- GitHub’s releases endpoint must retain drafts and prereleases while distinguishing an empty
  successful collection from an unavailable collection.
- The mode must use the existing report, unavailable-field, pagination, discovery, and combo
  contracts consistently across plain, table, and JSON output.
- The schema must describe nullable release fields without conflating a missing title or author
  with a failed release fetch.

## Confidence

High. Existing drift, activity, issues, and settings modes provide established REST retrieval,
partial-result, report-rendering, discovered-mode, combo, and versioned-schema patterns.

## Recommendation

Create a focused technical design before tasks. It should settle the release result shape,
pagination and availability semantics, report summaries, and schema/collection integration. This
is one coherent report and does not need to be split.

## Similar past work

- `add-activity-processor` established a discovered, combinable report with a dedicated versioned
  schema and partial-data behaviour.
- `release-drift` already uses GitHub release data but deliberately considers only the latest
  stable release.
- `combo-reports` established discovered-mode collection integration.
