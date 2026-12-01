# Tasks: Quiet unavailable optional security features

- [x] 1. Add a focused failing test for an optional security alert endpoint returning a generic forbidden response.
- [x] 2. Treat optional security-feature forbidden responses as debug-level unavailable data, omitting derived metrics without making the result partial.
- [x] 3. Run the focused and required repository verification gates.
- [x] 4. Add focused coverage for an Actions variables or secrets list returning not-found while preserving the successful-empty-list case.
- [x] 5. Treat Actions variables and secrets not-found responses as debug-level unavailable data without making the settings result partial, then rerun the verification gates.
