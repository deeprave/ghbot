# Repository selection

#### Requirements

- The repeatable global `--repo` option accepts direct names, `@path` UTF-8 list files and `@-`
  standard input. The former separate `--repos` option is removed.
- Repository sources expand in argument order; bare names expand over configured owners and
  qualified names select their owner directly. Deduplication ignores case, retains first spelling
  and warns on duplicates.
- List sources support commas and lines, ignore blank entries and comment lines, and reject
  empty, invalid, unreadable or undecodable input before authentication or scanning.
- Repository entries cannot contain `@`; list entries are not nested source directives.
- Repeated `--repo @-` is rejected with a clear usage error before consuming standard input.
- Explicit selections retain existing repository validation, unavailability and exit behaviour;
  omitting selections retains owner-based discovery.

#### Scenarios

- **Given** direct entries interleaved with a file, **when** repositories are selected, **then**
  the file entries are expanded at its position and duplicates retain the first occurrence.
- **Given** `--repo @-`, **when** valid list content is supplied on standard input, **then** it is
  processed under the same rules as file content.
- **Given** an empty or unreadable list, **when** the command is invoked, **then** it reports a
  usage error before authentication or scanning.
