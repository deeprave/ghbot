# Summary: Release ghbot 1.3.0

## Summary

ghbot 1.3.0 publishes the reporting improvements introduced since v1.2.0, with current JSON schemas that describe the activity and security report data the release emits.

## Outcome

Consumers can use the updated activity and security schema identifiers to validate the current report output, alongside the new Dependabot lifecycle, alert-age, and workflow-failure information.

## What changed

- Released Dependabot pull-request lifecycle dates in activity reports.
- Released oldest Dependabot alert dates by severity in security reports.
- Released workflow-failure reporting split across default, non-default, and unknown branches.

## Key decisions and limits

Installed schemas describe current output only. Consumers needing to validate historical report data retain the matching schema resource with that data.
