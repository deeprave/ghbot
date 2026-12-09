# Estimate: Improve Dependabot report

## T-shirt size

L

## Breakdown

- New files: 1 (`design.md`); no new production module is expected.
- Modified production files: approximately 5: activity and security processors, their collection
  renderers, two versioned JSON schemas, and `README.md`.
- Modified test files: approximately 5–6: activity processor/report, security processor/report,
  and report-schema validation.
- Estimated implementation tasks: 7–8.

## Key risks

- The activity and security metrics come from different GitHub APIs: GraphQL pull requests expose
  `closedAt`, while paginated Dependabot REST alerts expose `created_at`.
- The existing `1.0` schemas are distributed with released ghbot `1.2.0`; additions must preserve
  every established key and accurately express nullable/unavailable severity-date mappings.
- Security summaries aggregate counts today. The oldest timestamp map needs a distinct minimum
  aggregation while preserving partial and disabled-feature semantics.
- Plain output must remain readable when displaying five count-and-date severity categories,
  without widening the compact table unnecessarily.
- Workflow-run health currently has no branch identity. The change must retain the default branch
  from core activity, validate GitHub's `head_branch`, and preserve existing overall health when
  branch-category detail cannot be established.

## Confidence

High. Both processors already paginate the necessary resources, classify Dependabot data, and have
direct schema, rendering, and unavailable-data extension points.

## Recommendation

Create a technical design before tasks. The change spans two public report contracts, two schemas,
two different aggregation rules, and workflow branch classification. It should fix the exact
metric shapes, null behaviour, branch-category semantics, and plain-output layout before
implementation.

## Similar past work

- `security-add-severity` added Dependabot severity metrics through processor, summary, schema,
  rendering, documentation, and focused tests.
- `add-activity-processor` established the activity pull-request lifecycle and abandonment-notice
  reporting path.
