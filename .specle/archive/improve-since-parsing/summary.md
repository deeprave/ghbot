# Summary: Flexible activity date filters

## Summary

Activity reports accept human-friendly `--since` expressions alongside ISO dates and times.

## Outcome

The cutoff works consistently in standalone, combo and multi-report use. Local dates and times use the system timezone and are converted to UTC.

## What changed

Expressions include rolling days, weeks, months and years; current and previous calendar periods; and week, month and year to date. Invalid expressions are rejected before scanning.
