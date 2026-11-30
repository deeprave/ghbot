# Add workflows processor

## Outcome

Add a standalone `workflows` processor that reports GitHub Actions workflow identity, path, state,
and lifecycle timestamps for every selected repository.

## Scope

- Paginated GitHub Actions workflow-list retrieval.
- Plain, table, JSON, output-file, and versioned-schema integration.
- State preservation without a closed enumeration, allowing new GitHub states to remain visible.
- Existing partial-result and fatal-error conventions.

## Boundaries

- It reports workflow definitions registered by GitHub, not execution health or workflow source.
- It is excluded from `combo`.

## Verification

Unit tests will cover pagination, representative enabled/disabled/unknown states, fetched-empty and
unavailable outcomes, output rendering, and schema validation.
