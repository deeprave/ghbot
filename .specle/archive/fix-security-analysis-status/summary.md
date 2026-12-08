# Summary: Preserve settings status without security analysis

## Summary

ghbot now treats an absent optional `security_and_analysis` block as normal unavailable configuration.

## Outcome

Settings reports remain successful when GitHub omits optional security analysis, with the affected
metrics explicitly marked `disabled` rather than `error`.

## What changed

- Kept expected absent security analysis separate from API failures.
- Reported its four dependent settings as disabled unavailable data.

## Key decisions and limits

Forbidden responses and genuine API failures retain their existing availability and partial-result
handling.
