# Tasks: Combine repository command input

## 1. Parse ordered sources

- [x] 1.1 Adapt current repository-selection tests to exercise direct values and ordered `@file`
  and `@-` expansion, including comments, commas and mixed sources. (File:
  `tests/unit/test_main.py`.)
- [x] 1.2 Implement ordered source expansion in the existing CLI parsing path, keeping bare and
  qualified names, configured-owner expansion and case-insensitive deduplication. (File:
  `src/ghbot/__main__.py`.)

## 2. Handle invalid inputs before scanning

- [x] 2.1 Exercise invalid, empty, unreadable or undecodable sources and missing-owner errors,
  including a check that authentication and scanning are not reached. (File:
  `tests/unit/test_main.py`.)
- [x] 2.2 Return clear usage errors for invalid sources and preserve existing explicit-selection
  and unavailable-repository semantics. (File: `src/ghbot/__main__.py`.)
- [x] 2.3 Reject `@` in direct or expanded repository entries before authentication, including
  entries read from files or standard input. Adapt existing input validation coverage as needed.
- [x] 2.4 Reject repeated `--repo @-` with a clear usage error before reading standard input.

## 3. Update the CLI and reference

- [x] 3.1 Remove the separate `--repos` option and update CLI help and README with direct, file and
  stdin examples. Adapt existing current-behaviour coverage; do not add tests solely for absence
  of a removed option. (Files: `src/ghbot/__main__.py`, `README.md`, `tests/unit/test_main.py`.)
- [x] 3.2 Check the future multi-report stdin collision boundary is documented without implementing
  unshipped report-selection features. (Files: change design and relevant CLI interface.)

## 4. Verify the result

- [x] 4.1 Check CLI help, examples and the intentional option removal; run focused existing
  selection tests and all project quality gates. (Files: relevant CLI tests and `README.md`.)
