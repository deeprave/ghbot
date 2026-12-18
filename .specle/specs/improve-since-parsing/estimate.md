# Estimate: Improve since parsing

- **Size:** M; **confidence:** medium.
- **Scope:** approximately 4–6 modified files, one focused parser module if useful, and four tasks.
- **Risks:** local timezone transitions, calendar clamping, parsing once per invocation, and
  preserving strict handling of timestamps received from GitHub.
- **Recommendation:** keep the change limited to existing activity cutoffs and their combo and
  multi-report routing. No additional processor date filtering or natural-language dependency.
