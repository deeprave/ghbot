# Add branch processor

## Outcome

Add a combinable `branch` processor that lists current branch names, protection state, and clearly
labelled head-commit author/timestamp context.

## Scope

- Paginated repository branch retrieval with branch protection state and head-commit projection.
- Plain, table, JSON, output-file, combo, and versioned-schema integration.
- Existing partial-result and fatal-error conventions.

## Boundaries

- GitHub has no branch-created-at or branch-creator field. The report deliberately uses head-commit
  metadata and labels it accordingly.
- It does not recover deleted branches or inspect branch history.

## Verification

Unit tests will cover pagination, protected and unprotected branches, nullable head authors,
fetched-empty/unavailable outcomes, report rendering, combo composition, and schema validation.
