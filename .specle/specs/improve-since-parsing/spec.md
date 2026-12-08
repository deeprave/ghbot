# Improve since parsing

## Problem

The strict offset-aware ISO-only `--since` interface has poor ergonomics for routine scans, while
unrestricted natural-language parsing would introduce ambiguity and dependency weight.

## Outcome

Provide a small deterministic grammar for ISO dates/date-times, rolling past periods, and prior
calendar week/month/year boundaries. Naive ISO input is local-time aware; every result is UTC.

## Scope

- Shared `--since` parsing and Click validation for activity and combo.
- Calendar-safe month/year subtraction without third-party natural-language parsing.
- Clear pre-scan diagnostics and focused boundary/DST-local-time coverage.

## Boundaries

- No broad prose parser, locale inference, or future-date grammar.
- This changes cutoff interpretation only; it does not alter report data contracts.

## Verification

Tests will freeze local-time bases and cover every grammar form, month-end clamping, calendar
boundaries, timezone conversion, invalid input, and identical activity/combo validation.
