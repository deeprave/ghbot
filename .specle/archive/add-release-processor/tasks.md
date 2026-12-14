# Tasks: Release processor

## 1. Retrieve and project complete release inventories

- [x] 1.1 Extend processor tests for release messages and unchanged primary/secondary rate-limit
  and ordinary-fatal propagation, retaining current retrieval and availability coverage. (Files:
  `tests/unit/test_release_processor.py`.)
- [x] 1.2 Retain an optional release message separately from public release records while
  preserving strict projection and established partial-result/unavailable handling. (Files:
  `src/ghbot/modes/release.py`.)

## 2. Define and render release documents

- [x] 2.1 Extend collection-report tests for every public metadata field in plain/table output,
  verbose-message inclusion only in plain output, and stable JSON omission. (Files:
  `tests/unit/test_release_report.py`.)
- [x] 2.2 Render complete release metadata in plain and table reports, including creation time in
  table rows, while keeping verbose messages outside the JSON schema. (Files:
  `src/ghbot/modes/release.py`, `src/ghbot/schemas/release/1.0.json`.)
- [x] 2.3 Preserve table structure when release metadata contains pipes or line breaks, and
  exercise this behaviour in the release report tests. (Files: `src/ghbot/modes/release.py`,
  `tests/unit/test_release_report.py`.)

## 3. Expose the report through every supported interface

- [x] 3.1 Extend CLI and combo tests for propagation of the global verbose setting to the release
  collection without changing other mode options. (Files: `tests/unit/test_main.py`,
  `tests/unit/test_release_report_mode.py`, `tests/unit/test_combo.py`,
  `tests/unit/test_report_schemas.py`.)
- [x] 3.2 Propagate the global verbose configuration through standalone and combo release mode
  options, and document verbose release-message output. (Files: `src/ghbot/__main__.py`,
  `src/ghbot/combo.py`, `src/ghbot/modes/release.py`, `README.md`.)

## 4. Verify the completed capability

- [x] 4.1 Validate the revised representative release JSON contract and run the required
  `uv run` pytest, Ruff, ty, and format gates. (Files: relevant release tests and schema.)

## 5. Address PR review

- [x] 5.1 Centralise Markdown table cell escaping and line-break handling; migrate activity, drift,
  issues, security, and release tables to the shared renderer. Audit callers for double escaping,
  preserving headings, ordering and alignment. Exercise representative output and special values.
- [x] 5.2 Retain release messages only when verbose plain output requires them, in standalone and
  combo processing, without changing public JSON or table output. Exercise both retention paths.
- [x] 5.3 Run all required quality gates and verify the revised behaviour.
