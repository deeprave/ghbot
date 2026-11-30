# Requirements: Combo argument forwarding

## Introduction

`combo` currently declares and forwards individual mode options itself. This has already required
activity-specific wiring and will repeat whenever a combinable processor gains an option. The
coordinator should instead forward supplied arguments to every selected processor while retaining
useful feedback for arguments that no processor recognises.

## Requirements

### Requirement 1: Forward processor arguments through combo

**User Story:** As an operator, I want to use a processor's documented controls with `combo`
without waiting for the coordinator to be manually extended.

#### Acceptance Criteria

1. THE `combo` command SHALL accept additional processor arguments after its own coordinator
   options and forward the supplied argument sequence to every selected combinable processor.
2. EACH processor SHALL consume the arguments it recognises and ignore arguments it does not own.
3. Existing `combo` format, output, and issues-label behaviour SHALL remain unchanged.

### Requirement 2: Report unused arguments

**User Story:** As an operator, I want feedback when no selected report uses an argument, so that
typos and irrelevant controls do not silently appear to work.

#### Acceptance Criteria

1. THE coordinator SHALL determine which forwarded arguments were consumed by at least one
   selected processor.
2. IF an argument is not consumed by any selected processor, THEN `combo` SHALL reject the
   invocation with a clear diagnostic identifying the unused argument.
3. An argument recognised by more than one processor SHALL be forwarded to each recognising
   processor without an ambiguity error.

## Boundaries

- This change concerns the `combo` CLI option-routing contract, not processor data collection or
  report schemas.
- Coordinator-owned options remain validated by `combo`.
- The design must preserve Click help and validation quality; accepting unknown arguments must not
  turn spelling mistakes into silent defaults.
