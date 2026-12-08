# Add tag processor

## Outcome

Add a combinable `tag` processor that lists every repository tag with its resolved target commit
SHA, including annotated tags.

## Scope

- Paginated tag-ref retrieval and annotated-tag dereferencing.
- Plain, table, JSON, output-file, combo, and versioned-schema integration.
- Existing partial-result and fatal-error conventions.

## Boundaries

- Tags are Git refs, not releases. No release information is inferred or included.
- Only tag name and underlying commit SHA are reported.

## Verification

Unit tests will cover lightweight and annotated tags, pagination, fetched-empty/unavailable
outcomes, rendering, combo composition, and schema validation.
