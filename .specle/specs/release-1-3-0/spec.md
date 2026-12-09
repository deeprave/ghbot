# Release ghbot 1.3.0

## Problem

The `v1.2.0` release predates the enhanced Dependabot and workflow-health reporting merged in
PR #84. The package and changelog do not yet identify that user-visible release, and the activity
and security schemas have been extended in place even though their identifiers promise versioned
contracts.

## Outcome

Release metadata identifies ghbot 1.3.0, with a concise changelog entry for the new reporting
capabilities. Activity and security consumers receive accurate current `1.1` schema identifiers,
while the published `1.0` schemas remain available for consumers that rely on their previous
contracts.

## Scope

- Set the project version to `1.3.0` and reconcile generated package metadata.
- Add a brief `1.3.0` changelog section covering Dependabot lifecycle dates, Dependabot alert age
  by severity, and branch-separated workflow failure health.
- Restore immutable activity and security `1.0` schema resources to their `v1.2.0` contracts.
- Publish activity and security `1.1` resources for the additive report fields, and make them the
  current schemas for report-name lookup.
- Keep canonical-ID lookup capable of loading both the historic and current activity/security
  resources; make `--schema --list` enumerate every installed name-and-ID pair while report-name
  selection continues to return the current schema.
- Update packaged-resource, registry, CLI, documentation, and schema-validation coverage.

## Boundaries

- No report-data behaviour changes beyond correcting the schema resources to describe the output
  already delivered in PR #84.
- No change to the `1.0` schemas for reports unaffected since `v1.2.0`.
- No publishing, tagging, or release-workflow execution is included in this change.

## Verification

Validate exact package/schema resource contents and IDs, historic and current canonical-ID lookup,
current report-name lookup, CLI listing, built distributions, and the repository quality gates.
