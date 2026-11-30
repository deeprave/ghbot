# Tasks: Fix logging and partial results for disabled security features

- [x] 1. Reproduce the Dependabot Advanced Security feature gate in existing security-processor coverage. (`tests/unit/test_security_processor.py`)
- [x] 2. Treat the recognised gate as disabled, omit its derived severity metric, and retain generic error handling for other failures. (`src/ghbot/modes/security.py`)
- [x] 3. Run the focused and required repository verification gates.

- [x] 4. Skip the dependent REST security-analysis fallback when GraphQL has established that the settings security section is unavailable. (`src/ghbot/modes/settings.py`)
