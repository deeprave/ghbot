# Proposed capability changes: multi-report selection

## Added: Explicit multi-report selection

### Requirements

- An invocation selects ordered collection-report modes directly or via UTF-8 `@file` and `@-`
  lists. Unknown, duplicate, non-reportable and empty selections fail before scanning.
- A repository selection and report selection cannot both consume stdin; repeated report stdin
  selection is rejected before reading.
- Selected reports share one repository discovery pass and preserve each section's data and
  unavailable/error semantics. Output sections follow selection order; JSON values retain their
  standalone shapes without a synthetic combined schema.
- Processor options apply to selected modes that use them and are ignored by other modes; options
  used by no selected mode produce a clear diagnostic.
- When table output is requested, a mode without a table renderer uses plain text while other
  sections render as tables. Fixed `combo` and standalone commands retain their behaviour.

### Scenarios

- Given `activity settings issues`, the result contains those sections in that order after one
  discovery pass.
- Given report names in a file mixed with direct selections, the file expands at its argument
  position and duplicates are rejected.
- Given both `--repo @-` and report `@-`, the command fails before reading stdin.
