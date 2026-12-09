# Changelog

All notable changes to ghbot are documented in this file.

## [1.3.0] - 2026-12-10

### Added

- Added Dependabot pull-request lifecycle dates and oldest alert dates by severity.
- Added workflow-failure reporting by default, non-default, and unknown branch.

### Changed

- Activity and security reports now use version 1.1 JSON schemas; version 1.0 remains available.

## [1.2.0] - 2026-12-08

### Fixed

- corrected unconfigured security analysis to not report partial

## [1.1.0] - 2026-11-30

### Fixed

- Corrected Dependabot pull-request classification when GitHub reports the author as `dependabot`.
- Clarified unavailable security and scanning feature messages.

### Added

- Added the `settings` report for consequential repository configuration and safe Actions inventory.
- Added the `activity` report for repository maintenance, backlog, Dependabot, and workflow health.

### Changed

- Moved schema discovery to the top-level `--schema` option.
- Combo JSON now uses each report section's standalone schema rather than a combined envelope schema.

## [1.0.0] - 2026-11-26

### Added

- Added explicit repository selection.
- Added combined reports.
- Added versioned report schemas and CLI discovery.
- Added resilient GitHub rate-limit handling.
- Enhanced security reports with per-severity Dependabot and code-scanning alert counts.
- Report unavailable repository data with clear reason markers and exit status 8 for explicit selections.
- Enhanced `issues` reporting with per-item metadata and merge-ready pull-request metrics.

## [0.30.0] - 2026-11-15

### Added

- Added environment-token authentication through `--env` or `env = true`, using
  `GITHUB_API_TOKEN` without invoking the GitHub CLI.
- Added discovery of private organisation repositories when the configured token can access them.

### Breaking changes

- Custom processor constructors used with `_main()` must accept the new keyword-only
  `owner_type: str | None = None` argument. Built-in processors default it to
  `None`.

### Changed

- Reorganised security, issues, and drift reporting into self-contained mode units with shared
  report styles, while preserving their existing command output and JSON contracts.

## [0.10.0] - 2026-11-09

### Added

- Added the `drift` command to report default-branch commits since each
  repository's latest stable release, including a PyPI publishing-configuration
  indicator.
