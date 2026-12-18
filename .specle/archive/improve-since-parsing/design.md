# Design: Improve since parsing

## Overview

Add a constrained user-input parser for the existing activity `--since` option. Activity, combo,
and multi-report routing already share its Click callback; normalise the value once at that boundary
so all repositories receive the same UTC cutoff. Preserve the existing strict timestamp parser for
GitHub API data and retain the default thirty-day activity window when no option is supplied.

## Parsing and timezone handling

- Accept ISO dates and date-times; preserve explicit offsets, and interpret timezone-less values
  as system-local at the target date and time. An ISO date means local midnight.
- Preserve unambiguous compact ISO date-time forms previously accepted by the activity CLI.
- Accept unambiguous basic ISO calendar dates as local midnight.
- Accept positive whole numbers with `days`, `weeks`, `months`, or `years`; days and weeks subtract
  elapsed time from the current instant. Months and years subtract calendar units in local time,
  preserving the local clock and clamping the day to the target month's last day.
- `last week`, `last month`, and `last year` mean local midnight at the start of the preceding
  calendar period; weeks start Monday.
- `this week`, `this month`, and `this year` mean local midnight at the start of the current
  calendar period; weeks start Monday.
- `week to date`, `month to date`, and `year to date` are aliases for the corresponding `this`
  expressions and resolve to the same local calendar boundary.
- Resolve local wall times using the system timezone at the target date, including its daylight
  saving offset, rather than using the current fixed offset for every date. Convert to UTC.
- Pass a canonical UTC instant to processors once per invocation; keep direct library use of the
  activity options compatible with existing offset-aware timestamps.

Use standard-library date and timezone facilities; do not add a general language parser. Reject
unsupported, ambiguous or invalid expressions with a useful Click diagnostic before scanning.
Translate platform local-time conversion errors to the same input diagnostic. For ambiguous or
nonexistent daylight-saving wall times, retain the system timezone's normal interpretation.
Existing GitHub timestamps continue through the existing strict normalisation path. CLI help and
README describe accepted examples and timezone semantics. No report shape or schema changes.
Allow a timezone to be injected for deterministic tests, retaining system-local behaviour by
default. Use `tzdata` as a development dependency so IANA timezone tests work on Windows.

## Capability impact

Add a since-parsing capability describing the existing activity cutoff and its expanded grammar;
the multi-report option-routing capability remains otherwise unchanged.

## Verification

Adapt existing activity and combo tests, exercising ISO and relative inputs, calendar boundaries,
month-end and leap-year clamping, local-to-UTC conversion including daylight-saving changes, invalid
input and one resolved cutoff across the invocation. Verify multi-report forwarding and run the
project quality gates.
