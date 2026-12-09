# Summary: Improve Dependabot report

## Summary

ghbot now reports meaningful Dependabot lifecycle and security-alert ages, together with
branch-separated workflow failures.

## Outcome

Maintainers can identify stale Dependabot updates, the oldest alert at each severity, and whether
workflow failures affect the default branch without mistaking missing branch metadata for a
non-default branch.

## What changed

- Added UTC-normalised lifecycle timestamps to activity Dependabot pull-request statistics.
- Added oldest Dependabot-alert dates by severity to security reports.
- Added default, non-default, and unknown workflow failure categories with workflow breakdowns.

## Key decisions and limits

Missing state-required Dependabot lifecycle timestamps make the metric unavailable rather than
reporting a misleading count. The compact activity table remains a high-level summary.
