# Lower feature-availability logging

## Bug

Expected GitHub security feature gates can be logged as errors. In particular, the legacy
repository-info security-alert fetch treats a forbidden vulnerability-alert response as a failed
operation, and partial GraphQL unavailability of optional settings security data is logged at error
level.

## Expected behaviour

Known disabled, unavailable, or policy-gated optional security features are recorded as unavailable
data and logged at debug level. A forbidden `security` section as the sole partial GraphQL result
does not make the repository result partial. Unknown API failures, malformed responses, combined
partial-section failures, and rate limits retain their existing severity and failure behaviour.

## Reproduction

Scan a repository where GitHub returns a feature-gated forbidden response for vulnerability alerts,
or a partial GraphQL error for the optional settings security section. Current code can emit an
error-level monitor event despite usable repository data.

## Root cause and approach

The info processor handles only not-found responses as expected security-alert unavailability, and
settings emits error events and an overall partial failure for every partial section. Recognise
feature-gated forbidden responses in the info path, and make a sole unavailable settings security
section debug-level without adding an overall failure. Keep all other API error paths unchanged.

## Evidence

The owner explicitly declined dedicated logging-only test coverage. Required repository quality
gates remain the verification evidence; unrelated security API failures retain their existing
coverage.
