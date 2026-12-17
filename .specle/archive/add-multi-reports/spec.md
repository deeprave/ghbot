# Add multi-report selection

## Outcome

Allow one ghbot invocation to select an explicit ordered set of reportable modes, rather than
always using the fixed composition of `combo`.

## Scope

- Accept multiple report names after the global selection options, for example
  `ghbot --repo owner/repo activity settings issues release`.
- Expand an `@path` report-list argument, and `@-` from standard input, into whitespace-separated
  report names.
- If repository selection supports `--repo @-`, reject using standard input for both repository
  and report lists before reading either source.
- Scan each selected repository once and render the selected report sections together in the
  supplied order.
- Allow every discovered mode with a collection-level report, including `settings`, whether or
  not it participates in the fixed `combo` composition.
- Preserve the established plain, table, JSON, output-file, incomplete-result, and explicit
  repository-unavailability conventions wherever the selected reports support them.
- Route options to every selected processor that uses them; inapplicable options do not fail other
  processors.

## Boundaries

- `combo` remains available and retains its fixed, discovery-keyed composition.
- Modes without a collection report, currently including `info`, are not selectable for a
  combined report.
- List files provide report names only; they are not configuration files and do not introduce
  comments, report options, or shell-style quoting.
- General forwarding for the existing `combo` command remains independently planned by
  `add-combo-arg-forwarding`.
- The combined JSON document remains dynamic composition of standalone report documents; it does
  not create a synthetic combined JSON schema.

## Verification

Exercise direct, file, and standard-input selection; ordered rendering and JSON sections; invalid,
non-reportable, duplicate, unreadable, and empty selections; one-scan execution; and preservation
of existing standalone and `combo` behaviour.
