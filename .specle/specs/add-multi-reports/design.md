# Design: Multi-report selection

## Overview

Extend CLI dispatch to recognise ordered report selections and `@` report lists while preserving
ordinary single-command parsing and the existing `combo` and `--schema` paths. Resolve and validate
the entire selection before authentication or repository discovery. Reuse `run_combo` with the
ordered selected modes and `CombinedCollectionReport` for one discovery pass and dynamic output.

```text
global options + ordered names / @file / @- -> selection validation
  -> ordered reportable modes -> shared runner -> plain / table / JSON sections
```

Preflight raw parsed selector values for `--repo @-` plus report `@-` before either source is read;
reject repeated report `@-` as stdin can be consumed only once. Expand UTF-8 list content by
whitespace, preserve occurrence order, reject empty or unreadable sources, unknown names and
duplicates with a usage error. Resolve reportability by the actual collection factory rather than
`combine_key`: `settings` is reportable, `info` is not. Reject `combo` as a report name.

## CLI and rendering

Support common format and output-file options and route processor-specific options to every selected
mode that recognises them. Ignore an option for modes that do not use it; validate values for modes
that do. Report options that no selected mode recognises. Preserve standalone parsing and defaults.
General forwarding for fixed `combo` remains separate.
Multi-report `--help` displays the selected reports' options without starting a scan.

`settings` cannot render table format. For a multi-report `--table` request, render sections that
support tables as tables and `settings` as plain text; do not reject the invocation. JSON retains
each standalone document under its mode key, without a combined schema. Sections retain order.

Preserve the current combined runner's rate-limit, fatal error, unavailable-repository and exit-code
behaviour. Fail selection and applicable option validation before authentication, including
list-file errors and the stdin conflict.
For exit codes 4 and 8, log the same incomplete-report or unavailable-repository diagnostic as
the existing `combo` command after writing the report.

## Capability impact

Add an explicit multi-report selection capability. Preserve the existing repository selection and
release inventory capabilities and the fixed `combo` composition.

## Verification

Adapt relevant CLI and combined-runner coverage for direct, file and stdin selections; mixed order;
invalid and non-reportable names; duplicate and empty input; pre-read stdin conflicts; mixed table
support and processor options; output formats; and a single discovery pass. Check standalone and combo remain
unchanged, then run the project gates through `uv run`.
