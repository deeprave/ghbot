# Tasks: Improve since parsing

- [x] 1. Adapt existing parser coverage and implement deterministic ISO, rolling and current/prior
  calendar expressions, including `to date` aliases, with system-local timezone handling and UTC output.
- [x] 2. Integrate the shared Click validation path for activity, combo and multi-report routing,
  resolving a relative expression once per invocation while preserving API timestamp handling.
- [x] 3. Update CLI help and README with the supported forms and timezone semantics.
- [x] 4. Verify calendar and daylight-saving boundaries, invalid inputs and all project gates.
- [x] 5. Accept unambiguous compact ISO date-times while rejecting ambiguous numeric dates.
- [x] 6. Accept basic ISO calendar dates and use an injected timezone with development-only
  `tzdata` for portable daylight-saving tests.
- [x] 7. Translate local-time conversion `OSError` to an input diagnostic and strengthen the
  existing CLI routing test to check an exact fixed cutoff.
