# Requirements: Improve since parsing

## Introduction

`--since` currently accepts only offset-aware ISO-8601 timestamps. This is precise but needlessly
awkward for routine activity windows. Operators should be able to express common past cutoffs
without adding a permissive natural-language parsing dependency.

## Glossary

- **System timezone**: The local timezone of the running system at parsing time.
- **Rolling expression**: A positive whole-number quantity followed by `days`, `weeks`, `months`,
  or `years`, meaning that far before the current instant.
- **Calendar expression**: `last` or `this` followed by `week`, `month`, or `year`, resolved from
  the current local date to the start of the preceding or current calendar period respectively.

## Requirements

### Requirement 1: Accept explicit and human-friendly cutoffs

**User Story:** As an operator, I want to express a practical `--since` cutoff without manually
constructing a timestamp.

#### Acceptance Criteria

1. THE parser SHALL accept ISO-8601 date-times with or without an offset and ISO-8601 dates.
2. WHEN an ISO date-time has no offset, THE parser SHALL interpret it in the system timezone.
3. WHEN an ISO date has no time, THE parser SHALL interpret it as local midnight in the system
   timezone.
4. THE parser SHALL accept positive whole-number rolling expressions: `N days`, `N weeks`,
   `N months`, and `N years`.
5. THE parser SHALL accept `last week`, `last month`, and `last year`.
6. Every accepted expression SHALL produce a UTC instant before it reaches a processor.
7. THE parser SHALL accept `this week`, `this month`, and `this year`.
8. THE parser SHALL accept `week to date`, `month to date`, and `year to date` as aliases for
   `this week`, `this month`, and `this year` respectively.

### Requirement 2: Define deterministic relative semantics

**User Story:** As an operator, I want relative periods to mean the same thing across commands and
timezones.

#### Acceptance Criteria

1. A rolling expression SHALL mean that duration before the current instant; month and year
   arithmetic SHALL preserve local clock time and clamp an invalid day to the target month's end.
2. `last week` SHALL resolve to 00:00 on the Monday beginning the preceding calendar week.
3. `last month` SHALL resolve to 00:00 on the first day of the preceding calendar month.
4. `last year` SHALL resolve to 00:00 on 1 January of the preceding calendar year.
5. Calendar expressions SHALL be calculated in the system timezone before conversion to UTC.
6. `this week` SHALL resolve to local midnight on the Monday beginning the current week.
7. `this month` SHALL resolve to local midnight on the first day of the current month.
8. `this year` SHALL resolve to local midnight on 1 January of the current year.

### Requirement 3: Reject unsupported prose safely

**User Story:** As an operator, I want invalid cutoffs rejected clearly rather than guessed.

#### Acceptance Criteria

1. THE parser SHALL reject unsupported natural-language phrases and ambiguous numeric dates.
2. Rejection SHALL occur at CLI validation before repository discovery or API work.
3. Activity and combo SHALL use the same parsing and validation behaviour.

## Boundaries

- No general natural-language date dependency or locale inference.
- No support for `tomorrow`, future expressions, weekday names, abbreviated units, or ambiguous
  numeric date formats.
