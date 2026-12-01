# Summary: Fix remaining availability log noise

## Summary

ghbot now treats unavailable optional security and Actions configuration endpoints as expected availability gaps.

## Outcome

Reports preserve explicit unavailable values without noisy error logs or partial results when GitHub does not expose optional settings.

## What changed

- Quieted forbidden responses from optional security alert and analysis endpoints.
- Quieted not-found responses from Actions variables and secrets lists.
- Preserved successful empty Actions lists as empty lists.

## Key decisions and limits

The change affects only expected unavailable feature endpoints; ordinary API errors and rate limits retain their existing handling.
