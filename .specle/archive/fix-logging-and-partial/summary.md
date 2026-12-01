# Summary: Fix logging and partial results for disabled security features

## Summary

ghbot now treats disabled GitHub security features as expected unavailable data across security and settings reports.

## Outcome

Disabled Dependabot alerts and unavailable settings-security sections no longer produce misleading error logs or partial results.

## What changed

- Recognised Dependabot Advanced Security gates as disabled feature availability.
- Omitted derived security data when its parent feature is disabled or unavailable.
- Normalised disabled security metrics as unavailable null values.

## Key decisions and limits

Only recognised disabled-feature responses are quiet; genuine API failures retain their existing error handling.
