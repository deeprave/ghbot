# Requirements: Update README

## Introduction

The README accurately documents individual commands and their data contracts, but it assumes a
reader already understands why they would use ghbot. New operators need a brief, concrete account
of the questions it answers across a suite of repositories, followed by credible examples of both
interactive and agent-assisted use.

## Requirements

### Requirement 1: Introduce ghbot in practical terms

**User Story:** As a prospective user, I want to quickly understand what ghbot helps me learn
about a portfolio of GitHub repositories, so that I can decide whether it fits my maintenance
workflow.

#### Acceptance Criteria

1. The README SHALL explain that ghbot gathers read-only repository reports across one or more
   owners.
2. The introduction SHALL name representative maintenance questions, such as security posture,
   open work, release drift, consequential settings, and recent activity.
3. The introduction SHALL direct readers to detailed command and data-contract documentation
   without duplicating it in prose.

### Requirement 2: Show useful commands and report selection

**User Story:** As an operator, I want examples tied to real maintenance questions, so that I can
choose an appropriate report and output format.

#### Acceptance Criteria

1. The README SHALL include concise, copyable examples using current public command syntax.
2. Examples SHALL cover a representative selection of standalone reporting and a combined
   repository-posture scan.
3. Each example SHALL state the question or outcome it serves rather than merely repeat option
   names.
4. Examples SHALL not suggest unsupported options, unavailable report modes, or output fields.

### Requirement 3: Describe human and agent-assisted flows responsibly

**User Story:** As a maintainer of many repositories, I want examples of how people and tools can
use reports to reduce routine investigation, without confusing reporting with automatic change.

#### Acceptance Criteria

1. The README SHALL describe at least one human-operated flow from scan through review and
   follow-up.
2. The README SHALL describe at least one agent-assisted flow in which structured report output
   supports prioritisation or preparation, while a human retains control of repository changes.
3. The flows SHALL state that ghbot does not modify repositories, create issues, merge pull
   requests, or alter security settings.
4. The flows SHALL treat unavailable data and exit status 8 as signals for follow-up rather than
   as successful complete coverage.

## Boundaries

- The existing detailed command, authentication, configuration, schema, and availability
  reference remains authoritative and is updated only where reorganisation requires it.
- The change does not promise a particular agent framework or prescribe automated remediation.
