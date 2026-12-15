# Combine repository command input

## Outcome

Unify explicit repository input under repeatable `--repo`: direct entries remain supported, while
an `@path` entry loads repository names from a file and `@-` loads them from standard input.
Remove the separate `--repos` option.

## Scope

- Recognise `--repo @path` as a repository-list file and `--repo @-` as repository-list standard
  input.
- Preserve direct `--repo` entries, bare-repository expansion, qualified repositories, ordering,
  deduplication, validation, and explicit-selection discovery behaviour.
- Retain the established repository-list text rules: UTF-8 input, comma or line-separated
  entries, blank-line and comment-line skipping.
- Reject repeated `--repo @-` with a clear usage error; standard input is consumed only once.
- Reject an invocation that tries to use standard input for both repository selection and the
  `add-multi-reports` report-list syntax.
- Remove `--repos` from CLI parsing, help, tests, and documentation.

## Boundaries

- `@` has this special meaning only as the complete value of a `--repo` occurrence; ordinary
  direct repository entries retain their current syntax.
- This change does not alter owner-based discovery when explicit repository selection is absent.
- It does not change report selection or report-list parsing. The cross-feature stdin collision is
  detected only when multi-report selection is present.
- The pending `add-multi-reports` change remains independently deliverable; this definition
  records a compatibility contract, not a delivery dependency.

## Verification

Test direct, file, and stdin repository sources; mixed-source ordering and duplicate handling;
unreadable/undecodable/empty inputs; removal of `--repos`; no-owner bare-entry errors; and the
two-stdin rejection before authentication or scanning.
