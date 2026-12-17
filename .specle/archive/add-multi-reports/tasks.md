# Tasks: Multi-report selection

- [x] 1. Adapt CLI selection coverage and implement ordered direct and UTF-8 list expansion,
  reportability checks and diagnostics before scanning, including stdin conflict preflight.
- [x] 2. Wire multi-report dispatch into the existing CLI without changing standalone commands,
  fixed combo or schema dispatch; route options to applicable selected processors.
- [x] 3. Connect ordered reportable modes to the existing shared runner and combined renderer;
  preserve report defaults, output ordering and failure/exit behaviour; render sections without
  table support as plain text when table output is requested.
- [x] 4. Update CLI help and README, and adapt current behavioural coverage for ordered rendering,
  list input, one discovery pass and existing invocation compatibility.
- [x] 5. Verify each acceptance criterion and run the project quality gates.
- [x] 6. Restore the existing combined-report diagnostics for rate-limit and unavailable-repository
  exit codes in the multi-report command.
- [x] 7. Add multi-report help and strengthen existing selection and stdin-conflict checks to
  demonstrate pre-scan and pre-read validation.
