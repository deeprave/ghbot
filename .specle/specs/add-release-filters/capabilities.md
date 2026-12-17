# Proposed capability changes: release inventory report

## Updated: Release inventory report

Replace the existing requirement and scenario that prereleases are always retained:

- By default, exclude prereleases; `--prerelease` includes stable and prerelease entries.
- Preserve draft handling and the existing release record and error contracts.
- `--limit N` selects at most N matching releases per repository in GitHub's returned order;
  `--last` is equivalent to `--limit 1`. Without a limit all matches are included.
- Apply filtering before limiting, including across pages; verbose messages remain matched to
  their selected release. Standalone and combo expose the same options.

### Scenarios

- Given stable and prerelease entries, the default report omits prereleases and `--prerelease`
  includes both types.
- Given prereleases preceding stable releases across pages, a stable-only limit counts matching
  stable releases rather than the skipped prereleases.
- Given `--last`, each repository reports at most its first matching release in GitHub's order.

Preserve the current capability's unrelated requirements and scenarios.
