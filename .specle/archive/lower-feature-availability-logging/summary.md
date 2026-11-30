# Summary: Lower feature-availability logging

## Summary

ghbot now treats disabled optional security features as expected unavailable data rather than
error-level scan failures.

## Outcome

Repository reports distinguish disabled vulnerability alerts from a successful zero-alert result,
while expected unavailable settings-security data remains quiet.

## What changed

- Lowered recognised unavailable vulnerability-alert and settings-security events to debug level.
- Preserved unavailable-data metadata for disabled vulnerability alerts.
- Retained error handling for unrecognised API failures and rate limits.

## Key decisions and limits

A forbidden GraphQL security field makes the coarse security section unavailable; dependent REST
analysis is intentionally not reported separately.
