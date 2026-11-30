# Tasks: Lower feature-availability logging

- [x] 1. Classify known feature-gated vulnerability-alert responses as debug-level unavailable data, distinct from a successful zero-alert result. (`src/ghbot/processor.py`)

- [x] 2. Preserve quiet settings-security semantics.
  - [x] 2.1 Log a sole forbidden settings security section at debug level without making the repository result partial. (`src/ghbot/modes/settings.py`)
  - [x] 2.2 Remove the superseded dedicated logging-only tests, as directed by the owner. (`tests/unit/test_info_processor.py`, `tests/unit/test_settings_processor.py`)
