# Summary: Release inventory report

## Summary

ghbot can now inventory GitHub releases across selected repositories, either directly or as part
of a combined report.

## Outcome

Maintainers can inspect release tags, titles, timestamps, authors, and draft or prerelease status
in plain, table, or JSON output. Verbose plain output includes release messages when available.

## What changed

- Added the `release` command, combo integration, and a versioned JSON schema.
- Unified Markdown table rendering and cell escaping across reports.

## Key decisions and limits

The report covers GitHub releases rather than tag-only references. Release assets and download
metrics are outside its scope.
