# Add Actions lock health processor

## Problem

GitHub’s Actions dependency lockfile is a useful new supply-chain control, but ghbot cannot show
which repositories have adopted it or inventory the commits they have locked.

## Outcome

Add a standalone `actions` processor that reads `.github/workflows/actions.lock` from the default
branch and reports absence, validity, schema version, onboarded workflows, locked dependencies, and
summary counts. Invalid or unsupported files are explicit health issues, while an absent file is a
valid not-adopted state.

## Scope

- Read-only repository-content retrieval and defensive parsing of the published Actions lockfile
  format.
- Valid/absent/invalid-or-unsupported/unavailable status distinctions.
- Lockfile version, workflow paths, dependency keys, source references, resolved commits, available
  identity metadata, and counts.
- Plain, JSON, output-file, and versioned-schema integration.

## Boundaries and assumptions

- The current lockfile format is versioned but pre-1.0 and may change. The processor will support
  explicitly recognised versions and report others rather than guessing.
- The lockfile is evidence of recorded pins, not independent proof of current provenance, coverage,
  enforcement, or action safety.
- `gh actions-lock` remains the authoritative generator and verifier; ghbot does not invoke it.

## Verification

Unit tests will cover missing content, supported valid fixtures, malformed and unsupported versions,
nullable optional metadata, unavailable content, plain/JSON rendering, and schema validation.
