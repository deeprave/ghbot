# Bugfix: Quiet unavailable optional security features

## Bug

Security scans log `failed to fetch dependabot alerts` and mark a repository partial when GitHub
returns an authorisation response for an optional security feature. Settings scans also log and
become partial when GitHub returns not-found for the optional Actions variables or secrets lists.

## Expected and actual behaviour

An optional security feature that GitHub does not allow the scan to read is unavailable data. Its
primary metric must be `null`, derived metrics must be omitted, and the event must be debug-level;
it must not make the repository partial. Currently only recognised product-gate wording receives
that treatment, while generic `GitHubForbiddenError` responses become errors and partial results.
Actions list not-found responses must remain unavailable `null` data rather than being invented as
empty lists, but they are likewise expected feature availability and must not make a report partial.

## Reproduction

Run the security processor against a repository whose Dependabot, code-scanning, secret-scanning,
or related settings-security endpoint returns `GitHubForbiddenError`, such as “You are not
authorized to perform this operation”. Run the settings processor against a repository for which
the Actions variables or secrets list endpoint returns `GitHubNotFoundError`.

## Root cause and approach

The security processor treats only a small list of explicit disabled-feature messages as expected
unavailability. Extend its optional-security availability handling to all forbidden responses,
without weakening rate-limit or other API-error handling. Align settings-security handling where
the unavailable feature gate would otherwise create a partial result. Treat Actions list not-found
responses as debug-level unavailable data while preserving empty successful lists as `[]`.

## Evidence

Add focused coverage for generic forbidden security responses and Actions list not-found responses;
validate that they are quiet unavailable data rather than partial errors. Run the required
repository gates.
