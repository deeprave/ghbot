# Estimate: Combine repository command input

## Size: M

- New product files: approximately 0; modified files: approximately 3–4, including CLI, current
  tests and README; plus change-planning artifacts.
- Approximately 4 implementation and verification tasks.
- Confidence: high on the existing input path, medium on stdin and error-handling details.

This changes a public option and adds ordered expansion of files and standard input while
preserving discovery semantics. Risks are silently changing candidate order or deduplication,
reading stdin at the wrong time, and losing actionable errors for empty or unreadable sources.

## Recommendation

Use a design and implement within the existing global parsing path. No new runtime dependency is
needed. The future multi-report stdin collision is conditional on that feature existing; do not
introduce a dependency on queued work or invent its CLI.

## Similar work

The archived `explicit-repo-selection` change established direct and file input, owner expansion,
deduplication and explicit-selection behaviour. `refactor-commands` changed the public CLI.
