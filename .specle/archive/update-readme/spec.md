# Update README

## Outcome

Make the README an approachable starting point for people evaluating or operating ghbot, while
retaining its existing command and integration reference material.

## Scope

- Add a concise orientation to the repository-management problems ghbot helps investigate.
- Add representative command examples that connect the built-in reports to practical questions.
- Add short human-operated and agent-assisted repository-suite workflows that make clear what
  ghbot supplies and what remains the operator's decision.
- Reorganise the README where needed so the new guidance leads naturally into the detailed
  command, configuration, and JSON-schema reference.

## Boundaries

- This is documentation only: it introduces no CLI options, processors, report fields, schemas,
  authentication behaviour, or automation features.
- Examples must use the current public CLI and accurately state report limitations and
  availability semantics.
- Agent-assisted examples must not imply that ghbot mutates GitHub state; ghbot remains a
  read-only reporting tool.

## Verification

Review rendered Markdown, command syntax, report names, options, and stated behaviour against the
current CLI and README reference sections. Run the repository's documentation-relevant quality
checks if the implementation changes files covered by them.
