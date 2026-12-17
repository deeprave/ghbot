# Release inventory report

ghbot provides a `release` report, available standalone and through `combo`, listing selected
GitHub releases for each repository.

## Requirements

- Retrieve releases through paginated GitHub REST collection retrieval, retaining drafts and
  excluding prereleases by default; `--prerelease` includes them.
- Apply `--limit N` per repository after filtering; `--last` selects the first matching release in
  GitHub's returned order. Without a limit, include all matching releases.
- Keep verbose messages associated with their selected release. Standalone and combo reports expose
  the same release options.
- Expose each release's tag, nullable title, creation time, nullable publication time, draft and
  prerelease state, and nullable author login.
- Include a non-empty release message in verbose plain output; omit it from JSON and table output.
- Represent an empty successful collection as empty. Mark retrieval failures unavailable, while
  fatal and rate-limit errors propagate through the shared runner.
- Support plain, table, JSON, output-file, combo, and current versioned-schema retrieval.
- Keep metadata containing pipes or line breaks within the intended table cell and row. All report
  Markdown tables use shared cell rendering, with escaping applied once.

## Scenarios

- Given stable, draft, and prerelease releases, the default report excludes prereleases;
  `--prerelease` includes them and retains distinct tags and titles.
- Given prereleases before stable releases across pages, a stable-only limit counts matching stable
  releases rather than skipped prereleases.
- Given `--last`, each repository reports at most its first matching release in GitHub's order.
- Given a successful fetch with no releases, the release list is empty rather than unavailable.
- Given a recoverable retrieval failure, the release collection is unavailable and other
  renderable report data remains available as a partial result.
- Given verbose plain output and a release message, the report includes that message without
  adding it to JSON or table output.
