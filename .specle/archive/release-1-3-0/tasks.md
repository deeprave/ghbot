# Implementation tasks: Release ghbot 1.3.0

- [x] 1. Reconcile release and schema-version coverage
  - [x] 1.1 Update schema registry and CLI tests for current 1.1 selection, current-only
    canonical-ID lookup, and deterministic one-resource-per-report listings.
  - [x] 1.2 Update report-schema and distribution tests to validate current 1.1 contracts and
    every installed schema resource.

- [x] 2. Publish current versioned schema resources and registry support
  - [x] 2.1 Remove obsolete activity/security 1.0 resources and retain their 1.1 current resources
    with the delivered additive contracts.
  - [x] 2.2 Update `ghbot.schemas` resource mappings and schema-list behaviour to resolve only
    installed current IDs while retaining current report-name resolution.

- [x] 3. Reconcile release documentation
  - [x] 3.1 Set `pyproject.toml` to 1.3.0 and regenerate `uv.lock` through `uv lock`.
  - [x] 3.2 Update schema-version documentation for current-only installed resources.

- [x] 4. Reverify release artefacts
  - [x] 4.1 Run focused schema, CLI, and distribution checks, then the repository quality gates.
