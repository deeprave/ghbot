# Release inventory report

ghbot provides a `release` report, available standalone and through `combo`, listing every GitHub
release returned for each selected repository.

## Requirements

- Retrieve releases through paginated GitHub REST collection retrieval, retaining drafts and
  prereleases.
- Expose each release's tag, nullable title, creation time, nullable publication time, draft and
  prerelease state, and nullable author login.
- Include a non-empty release message in verbose plain output; omit it from JSON and table output.
- Represent an empty successful collection as empty. Mark retrieval failures unavailable, while
  fatal and rate-limit errors propagate through the shared runner.
- Support plain, table, JSON, output-file, combo, and current versioned-schema retrieval.
- Keep metadata containing pipes or line breaks within the intended table cell and row. All report
  Markdown tables use shared cell rendering, with escaping applied once.

## Scenarios

- Given stable, draft, and prerelease releases, the report includes all three and keeps tags and
  titles distinct.
- Given a successful fetch with no releases, the release list is empty rather than unavailable.
- Given a recoverable retrieval failure, the release collection is unavailable and other
  renderable report data remains available as a partial result.
- Given verbose plain output and a release message, the report includes that message without
  adding it to JSON or table output.
