# Add deployments processor

## Outcome

Add a standalone `deployments` processor that inventories repository deployments and reports the
most recent status of the latest deployment for each environment.

## Scope

- Paginated deployment retrieval, retaining ID, ref, environment, timestamps, and creator login.
- Per-environment selection of the latest deployment, followed by one bounded latest-status lookup
  per environment.
- Plain, table, JSON, output-file, and versioned-schema integration.
- Existing partial-result and fatal-error conventions.

## Boundaries and assumptions

- An environment’s current report status is the newest status attached to its latest deployment.
  It is not a broader claim about every historical deployment.
- Status states are preserved as GitHub provides them, without a restrictive enum.
- The report does not expose payloads, logs, target URLs, descriptions, or older status history.
- It is excluded from `combo` because it is a detailed inventory with per-environment enrichment.

## Verification

Unit tests will cover deployment pagination, environment grouping and latest selection, latest
status retrieval, empty statuses, independent per-environment status failure, representative and
unknown state preservation, report rendering, and schema validation.
