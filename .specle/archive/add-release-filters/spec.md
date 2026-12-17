# Add release filters

## Outcome

Make release reports show stable releases by default, with options to include prereleases and
limit the number of releases returned for each repository.

## Scope

- Exclude prereleases by default; `--prerelease` includes both stable releases and prereleases.
- `--limit N` limits the filtered list per repository, and `--last` is an alias for `--limit 1`.
- Apply filtering before limiting, consistently across plain, table and JSON reports and combo.
- Keep verbose release messages associated with the selected releases.

## Boundaries and open decisions

- This changes the existing default, which includes prereleases. Preserve draft handling and
  the release record and JSON schema unless a separate change is justified.
- With no limit, return all matching releases. Limit values and conflicting uses of `--limit`
  and `--last` need an explicit validation policy during design.
- Retain the existing GitHub release order for selecting and displaying results; confirm how
  that order defines `--last` during design.
- The queued `add-combo-arg-forwarding` change owns general option forwarding. This change must
  not depend on it; determine the appropriate release-option exposure through combo in design.

## Verification

Exercise filtering and per-repository limiting together, including pagination, empty results,
verbose messages, all output formats and combo. Verify CLI validation and the project gates.
