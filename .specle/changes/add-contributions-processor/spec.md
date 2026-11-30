# Add contributions processor

## Problem

ghbot has no compact report listing repository contributors with their GitHub-attributed counts
and account categories. Existing contributor-statistics work is deliberately detailed and not
suited to a combined repository overview.

## Outcome

Add a reportable and combinable `contributions` processor. It will produce one entry per GitHub
contributor with login, contribution count, and `user` or `bot` classification.

## Scope

- A discoverable CLI mode with plain, table, and JSON output, output-file support, combo
  composition, and a versioned JSON schema.
- Paginated repository contributor retrieval through the shared GitHub API boundary.
- Classification of each returned contributor using account type and the established bot-login
  convention.
- Established partial-result, unavailable-data, fatal-error, and rate-limit semantics.

## Boundaries and assumptions

- This change does not retrieve per-week additions, deletions, or commits; that belongs solely to
  `add-contributor-processor`.
- It reports GitHub’s contributor count as returned and does not normalise, infer, or combine
  identities.

## Verification

Unit tests will cover discovery and combo composition, pagination, user/bot classification,
fetched-empty and unavailable outcomes, report rendering, schema registration and validation. The
standard repository quality gates will run through `uv run`.
