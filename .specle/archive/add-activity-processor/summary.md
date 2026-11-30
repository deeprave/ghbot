# Summary: Add activity processor

## Summary

ghbot now provides an `activity` report for repository maintenance signals, including changes,
contributions, backlog, Dependabot activity, and workflow health.

## Outcome

Maintainers can compare current repository activity in plain text, table, or schema-backed JSON
without conflating it with release drift, security posture, or issue triage.

## What changed

- Added the standalone `activity` command and combo controls for its activity window, staleness,
  and Dependabot search depth.
- Added bounded activity collection, per-repository contributor counts, Dependabot abandonment
  detection, and workflow success and failure signals.
- Added the packaged activity JSON schema and standalone-schema validation for dynamic combo
  output.

## Key decisions and limits

Workflow success rate uses only successful and failed completed runs; other conclusions are
excluded. Activity data remains partial when a recoverable source or malformed timestamp affects
only one metric group.
