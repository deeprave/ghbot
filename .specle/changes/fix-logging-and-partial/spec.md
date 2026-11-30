# Fix logging and partial results for disabled security features

## Bug

The security processor logs `failed to fetch dependabot alerts` when GitHub reports that Advanced
Security is not enabled. Known feature-gate responses can also leave dependent security values in a
report despite the feature being unavailable.

## Expected behaviour

GitHub responses that explicitly identify an unavailable security feature as disabled are expected
availability conditions: they are logged at debug level, recorded as `disabled`, and do not make a
repository result partial. Metrics derived solely from that disabled feature are omitted from the
result. When GraphQL establishes that the settings `security` section is unavailable, its dependent
REST security-analysis fallback is skipped and cannot reintroduce partial status. Unrecognised API
failures, inaccessible resources, malformed data, and rate limits retain their existing behaviour.

## Reproduction

Run the security processor against a repository where GitHub rejects Dependabot alerts because
Advanced Security is not enabled. The response currently misses the Dependabot feature-gate match,
falls through to the generic error path, and marks the repository partial.

## Root cause and approach

Feature-gate translation recognises the Advanced Security wording for code scanning but not for
Dependabot alerts. Extend the recognised Dependabot gate, and ensure its dependent severity
breakdown is not retained when alerts are unavailable. Skip dependent REST settings analysis after
a forbidden GraphQL security section. Preserve existing generic error handling.

## Evidence

Adjust the existing disabled-Dependabot coverage to use GitHub's Advanced Security wording and
assert that the dependent severity metric is omitted and the result remains successful.
