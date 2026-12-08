# Add contributor statistics processor

## Problem

Current reports reduce repository contribution activity to a single contributor count. That loses
per-author commit totals, weekly churn, and anonymous authors who may still be important to a
repository’s history.

## Outcome

Add a standalone `contributor` processor that reports GitHub contributor statistics per
repository. Each entry retains its nullable author login, total commits, and weekly timestamped
addition, deletion, and commit figures.

## Scope

- A discoverable standalone CLI mode, plain and JSON output, output-file support, and a versioned
  JSON schema.
- Per-author statistics from GitHub’s contributor-statistics endpoint, including anonymous
  entries represented with `login: null`.
- Shared partial-result, unavailable-data, fatal-error, and rate-limit behaviour.

## Boundaries and assumptions

- The report is deliberately excluded from `combo`.
- It relays returned contributor statistics and does not infer missing identities or recreate
  statistics from individual commits.
- GitHub may calculate contributor statistics asynchronously; the implementation must treat a
  not-yet-available response as unavailable rather than an empty result.

## Verification

Unit tests will cover mode discovery and exclusion from combo, anonymous and authenticated
contributors, weekly field projection, fetched-empty and unavailable results, schema validation,
and plain/JSON rendering. The standard repository quality gates will run through `uv run`.
