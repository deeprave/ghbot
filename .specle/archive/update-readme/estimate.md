# Estimate: Update README

## Size: M

- New product files: 0; modified product files: approximately 1 (`README.md`).
- Approximately 3 implementation and verification tasks, plus Specle planning artifacts.
- Confidence: high on scope, medium on editorial effort.

The work is documentation-only, but spans the introduction, several report examples, and human
and agent-assisted workflows. The main risk is presenting unsupported CLI syntax or implying a
complete scan when repository data is unavailable. Verify examples against current CLI behaviour.

## Recommendation

Use a short design to preserve the existing reference while improving the entry point. Keep this
as one change; no dependency on queued CLI work is required.

## Similar work

The archived `refactor-commands` change updated command descriptions and schema documentation;
the recent `add-release-processor` change added a release report to the README.
