# Estimate: Multi-report selection

- **Size:** L; **confidence:** medium.
- **Scope:** approximately 5–8 modified files and 5 tasks; one small selection module may be
  useful. Existing combined runner and renderer can be reused.
- **Risks:** preserving Click command parsing, avoiding stdin consumption before conflict checks,
  recognising unkeyed reportable modes, unsupported table output, and shared failure semantics.
- **Recommendation:** keep this independent of argument forwarding; design and verify the CLI
  boundary carefully. Related work: `combo-reports` and `combine-repo-command`.
