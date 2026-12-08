# Add combo argument forwarding

## Problem

Combo manually declares and routes mode-specific flags. Activity exposed the maintenance burden:
new processor options require separate coordinator edits and otherwise silently use defaults.

## Outcome

Allow `combo` to forward supplied processor arguments to all combinable modes. Modes consume only
their own arguments; the coordinator rejects arguments that no selected mode consumed.

## Scope

- A mode-facing argument-consumption contract compatible with Click commands.
- Coordinator forwarding, consumed-argument accounting, and unused-argument diagnostics.
- Preserved format/output/labels behaviour and focused CLI tests.

## Assumption

Recognised arguments may be shared by multiple modes; each such mode receives them. The later
design stage will select the smallest Click-compatible mechanism that preserves standalone mode
validation and help.

## Verification

Tests will cover activity-style options through combo, shared options, unknown arguments, invalid
mode-owned values, and existing coordinator options. Full repository gates run through `uv run`.
