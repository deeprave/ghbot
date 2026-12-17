# Estimate: Release filters

- **Size:** M; **confidence:** medium.
- **Scope:** approximately 4–6 modified implementation, documentation and test files; four
  implementation tasks. No new production module expected.
- **Risks:** ordering and pagination, per-repository filtering, keeping verbose messages aligned,
  and consistent option handling in standalone and combo modes.
- **Recommendation:** design the option and collection flow together; no split or dependency is
  needed. Similar work: `add-release-processor` and `add-combo-arg-forwarding`.
