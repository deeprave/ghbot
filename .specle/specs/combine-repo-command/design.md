# Design: Combine repository command input

## Overview

Replace the separate `--repos FILE` option with ordered source expansion through the existing
repeatable global `--repo` option. Keep repository resolution in the CLI before the shared runner;
do not change discovery or reporting.

## Input flow

```text
global Click parsing -> merged owner configuration -> ordered --repo sources
  -> inline entries / UTF-8 file / stdin -> expand bare names for owners
  -> case-insensitive first-wins deduplication -> explicit_repositories -> existing runner
```

For each `--repo` occurrence in order, treat an entire value beginning with `@` as a source:
`@path` reads the named file, and `@-` reads standard input. Other values retain existing
comma-separated direct entries. Expand a list in place, parsing UTF-8 text with the existing
blank-line, comma-separated and comment-line rules. Accept UTF-8 BOM for consistency with current
files. Direct and expanded candidates share validation and owner expansion. Preserve insertion
order, first spelling, case-insensitive duplicate warnings, and the `None` versus explicit
selection distinction in the config consumed by the runner.

Reject `@` anywhere in a candidate repository entry after source expansion; a list entry is a
repository name, not another source directive. Validate before owner expansion and authentication.
Detect repeated `--repo @-` before consuming standard input and report a clear usage error.

Remove `--repos` from Click and describe the replacement syntax in help and the README. This is
an intentional CLI contract change. Empty sources, a bare `@`, invalid names, unreadable or
undecodable files, and unavailable stdin produce actionable usage errors before authentication
or scans. Do not treat an empty source as a request to discover all owner repositories.

## Future stdin interaction

The currently implemented CLI has no multi-report list parser. Its future `@-` form must reject
simultaneous `--repo @-` and report-list `@-` before either is read. This is a conditional
compatibility requirement, not a dependency or a reason to implement a speculative report
selector here. Preserve the source distinction so the future implementation can enforce it.

## Verification

Adapt current CLI tests to exercise direct, file and stdin input, occurrence order, mixed-source
deduplication, owner expansion and source errors. Verify CLI help and README, and confirm the
removed option is rejected as a normal manual CLI check; do not add tests solely asserting a
former option is absent. Existing runner tests continue to cover explicit discovery and exit
behaviour. Run the project's quality gates through `uv run`.

The existing release-inventory capability is unaffected. The new input interface should be
distilled as a proposed repository-selection capability.
