# Bugfix: Preserve successful settings results without security analysis

## Bug

Some repository responses omit `security_and_analysis` entirely because the optional security
features are not enabled. The settings processor treats that normal absence as an error and marks
the otherwise complete repository result `partial`.

## Expected and actual behaviour

When GitHub returns the repository successfully but omits `security_and_analysis`, the four
dependent settings are unavailable, not erroneous: `advanced_security`, `code_scanning`,
`secret_scanning`, and `secret_scanning_push_protection` must be omitted from meaningful output
and recorded as `disabled` unavailable data without making the repository partial.

Currently, the processor creates a synthetic API error for the absent block and appends it to the
result errors, so any other reported settings cause the repository status to become `partial`.

## Reproduction

Run the settings processor with a successful repository REST response that does not contain a
`security_and_analysis` member.

## Root cause and approach

The absent-block path shares a helper with actual fetch failures and manufactures a
`GitHubApiError`, which represents the expected absence as `error`. Record the absent block as
`disabled` unavailable data without an error object, while retaining error handling for malformed
responses and failed requests.

## Evidence

Add focused coverage for a successful response without `security_and_analysis`, confirming a
successful repository result with the four dependent metrics unavailable as `disabled`. Run the
required repository quality gates.
