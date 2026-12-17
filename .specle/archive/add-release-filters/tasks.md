# Tasks: Release filters

- [x] 1. Adapt existing release processor coverage for default filtering, opt-in prereleases,
  per-repository limits and pagination; implement selection and aligned verbose messages in
  `src/ghbot/modes/release.py`.
- [x] 2. Adapt CLI coverage and wire `--prerelease`, `--limit` and `--last`, including validation,
  through standalone release and the existing `src/ghbot/combo.py` option mapping.
- [x] 3. Update release command help and README; check plain, table, JSON and existing schema
  behaviour for the selected entries.
- [x] 4. Run focused checks and the project quality gates; verify the changed default and options.
