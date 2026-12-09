# Implementation tasks: Release ghbot 1.3.0

- [x] 1. Add release and schema-version coverage
  - [x] 1.1 Extend schema registry and CLI tests for current 1.1 selection, historic/current
    canonical-ID lookup, and complete deterministic schema listings.
  - [x] 1.2 Extend report-schema and distribution tests to validate retained 1.0 contracts,
    current 1.1 contracts, and all packaged activity/security resources.

- [x] 2. Publish versioned schema resources and registry support
  - [x] 2.1 Restore activity/security 1.0 resources from the v1.2.0 baseline and add their 1.1
    current resources with the delivered additive contracts.
  - [x] 2.2 Update `ghbot.schemas` resource mappings and schema-list behaviour to resolve every
    canonical ID while retaining current report-name resolution.

- [x] 3. Prepare package metadata and release documentation
  - [x] 3.1 Set `pyproject.toml` to 1.3.0 and regenerate `uv.lock` through `uv lock`.
  - [x] 3.2 Add concise 1.3.0 user-facing changelog and schema-version documentation.

- [x] 4. Verify release artefacts
  - [x] 4.1 Run focused schema, CLI, and distribution checks, then the repository quality gates.
