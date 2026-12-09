# Estimate: Release ghbot 1.3.0

## T-shirt size

M

## Breakdown

- New files: approximately 2 retained-current schema resources (`activity/1.1.json` and
  `security/1.1.json`).
- Modified production and package files: approximately 5 (`pyproject.toml`, `uv.lock`, schema
  registry, the two 1.0 resources, and documentation/changelog).
- Modified test files: approximately 4 (registry, CLI schema command, report schema validation,
  and distribution packaging).
- Estimated implementation tasks: 5.

## Key risks

- The current 1.0 activity and security files were changed after their published v1.2.0
  definitions. The release must recover their exact historical contracts without changing current
  report output.
- The registry currently has one resource path per report, so it must distinguish current
  report-name selection from canonical-ID lookup of retained historical resources.
- Built-distribution tests must prove that both historical and current resources are shipped;
  source-tree success alone does not establish release correctness.
- `uv.lock` is generated metadata and must be regenerated rather than edited manually.

## Confidence

High. The v1.2.0 tag supplies the exact 1.0 resource baseline, and existing schema registry,
CLI, and distribution tests provide direct extension points.

## Recommendation

Create a technical design before tasks. The work is compact but changes public schema identity and
backward-compatibility behaviour; the design should fix the registry model and resource matrix
before implementation.

## Similar past work

- `versioned-report-schemas` introduced package-local canonical schema IDs and registry lookup.
- `improve-dependabot-report` added the activity and security fields that require this release's
  schema minor-version bump.
