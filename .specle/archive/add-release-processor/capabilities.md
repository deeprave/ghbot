# Proposed capability changes: release processor

## Added

### Release inventory report

ghbot will provide a discovered `release` report, available standalone and through `combo`, that
lists every GitHub release returned for each selected repository.

#### Requirements

- The report retrieves releases through paginated GitHub REST collection retrieval and retains
  drafts and prereleases.
- Each release exposes its tag, nullable title, creation time, nullable publication time, draft
  and prerelease state, and nullable author login.
- Verbose plain output includes a non-empty GitHub release message, while normal JSON and table
  contracts omit that potentially multi-line content.
- An empty successful collection remains an empty collection; only retrieval failures make the
  release collection unavailable, while fatal and rate-limit errors propagate through the shared
  runner.
- The report supports plain, table, JSON, output-file, combo, and current versioned-schema
  retrieval.
- Table output keeps release metadata within its intended row and column when it contains pipes
  or line breaks.
- All report Markdown tables use shared cell rendering, with escaping applied once.

#### Scenarios

- **Given** a selected repository with stable, draft, and prerelease releases, **when** the
  release report runs, **then** it reports all three without merging tags and titles or filtering
  release states.
- **Given** a repository with no releases, **when** the release report runs successfully,
  **then** its release list is empty rather than unavailable.
- **Given** a recoverable release retrieval failure, **when** other report data is renderable,
  **then** the report identifies only the release collection as unavailable and preserves the
  partial result.
- **Given** verbose plain output and a release with a message, **when** the report renders,
  **then** it includes the message without adding it to normal JSON or table output.

Source: `requirements.md` Requirements 1–3; `design.md` API, error handling, and output sections.
