# ghbot

[![Validate](https://img.shields.io/github/actions/workflow/status/deeprave/ghbot/tests.yml?branch=main&label=validate&logo=github)](https://github.com/deeprave/ghbot/actions/workflows/tests.yml)
[![Security](https://img.shields.io/badge/security-CodeQL-blue.svg?logo=github)](https://github.com/deeprave/ghbot/security/code-scanning)
[![Maintenance](https://img.shields.io/badge/maintenance-active-brightgreen.svg)](https://github.com/deeprave/ghbot)
[![PyPI version](https://img.shields.io/pypi/v/ghbot.svg?logo=pypi&logoColor=white)](https://pypi.org/project/ghbot/)
[![Python versions](https://img.shields.io/pypi/pyversions/ghbot.svg?logo=python&logoColor=white)](https://pypi.org/project/ghbot/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE.md)

ghbot is a read-only command-line tool for investigating GitHub repositories across one or more
users or organisations. It helps maintainers answer questions such as:

- Which repositories have open security alerts or pull requests?
- Where have commits accumulated since the latest stable release?
- Which repository settings affect governance and automation?
- Where has maintenance slowed down, or are workflows failing?

Choose an individual report for a closer look, or use `combo` for a broader view. Reports are
available as readable text or structured JSON; most also offer a Markdown table. See the
[command reference](#commands-built-in-processors) and [JSON schemas](#json-schemas) for report
details and data contracts.

## Examples

After [setting up authentication](#authentication), replace `acme` with a GitHub user or
organisation:

```bash
# Get a combined view of security, open work, release drift, activity and releases.
uvx ghbot --owner acme combo --table

# Find open security alerts across the owner's repositories.
uvx ghbot --owner acme security --json --output security.json

# Find commits on default branches since the latest stable release.
uvx ghbot --owner acme drift --table

# Examine governance settings for one repository (settings is not part of combo).
uvx ghbot --repo acme/service settings

# Review recent maintenance activity and workflow health.
uvx ghbot --owner acme activity --table
```

Global options such as `--owner` and `--repo` go before the report command. A source checkout
can use `uv run ghbot` in place of `uvx ghbot`.

## Working with reports

For a human review, start with `combo`, investigate repositories that need attention with a
standalone report, then decide what follow-up is appropriate in GitHub. Use `settings` separately
when governance configuration is relevant.

For an agent-assisted review, save a JSON report and give it to your chosen agent to summarise,
prioritise or prepare follow-up for a person to review. The person remains responsible for deciding
and authorising any changes. ghbot itself does not modify repositories, create issues, merge pull
requests or alter security settings.

Treat unavailable data as a reason to investigate access or coverage, not as a clean result.
When an explicitly selected repository is unavailable, ghbot reports the reason and exits with
status 8 because expected data may be missing. Check the report and logs before acting; see
[availability and exit behaviour](#json-schemas) for details.

## Requirements

- By default, the [GitHub CLI](https://cli.github.com) (`gh`), installed and authenticated (`gh auth login`).
- Alternatively, an API token in `GITHUB_API_TOKEN` when using `--env` or `env = true`.

## Authentication

By default, `ghbot` has no credentials of its own. At startup it runs `gh auth token` and uses the
token that `gh` **already holds** from your `gh auth login` — it does **not** generate a new token.
Your effective access is therefore exactly your `gh` login's scopes.

Use the global `-e` / `--env` option, or set `env = true` in `ghbot.toml`, to read the API token
from `GITHUB_API_TOKEN` instead. `--no-env` overrides `env = true` for one invocation and returns
to the default `gh auth token` source. Environment-token mode never invokes `gh`; it fails clearly
if that variable is unset or empty. `GITHUB_TOKEN` is not used, so workflow tokens cannot change
local command behaviour accidentally.

The selected token is fetched once, cached in memory for the duration of the run, and never
written to disk. In the default mode, if `gh` is missing or you are not logged in, `ghbot` stops
with a clear message. `gh` is used **only** for the default token source — all repository data is
then fetched by calling the GitHub REST API **directly** (via `httpx` + `gidgethub`), not by
shelling out to `gh` for each request.

## Running

```bash
uvx ghbot --owner <owner> <command> [options]
```

`--owner` may be repeated or comma-separated, and targets a GitHub user or organisation. ghbot
scans repositories accessible to the configured token and skips archived repositories:

```bash
uvx ghbot --owner acme security
uvx ghbot --owner acme,globex issues --json --labels
```

(From a source checkout, use `uv run ghbot …` instead of `uvx ghbot …`.)

Use repeatable `--repo` to select specific repositories, a UTF-8 list file, or standard input:

```bash
uvx ghbot --repo acme/service --repo @repositories.txt security
printf 'acme/service\nacme/tools\n' | uvx ghbot --repo @- issues
```

List files and standard input accept comma- or line-separated names; blank lines and lines
beginning with `#` are ignored. Sources are expanded in the order supplied. Bare repository names
require configured owners; qualified `owner/repo` names do not. Duplicate selections are skipped
case-insensitively, retaining the first spelling.

## Commands (built-in processors)

### `security` — open security findings

Scans each repository for open **Dependabot**, **code-scanning**, and **secret-scanning** alerts,
and open **Dependabot pull requests** (and how many are ready to merge once approvals are ignored).

```bash
uvx ghbot --owner acme security [--plain | --table | --json] [--output FILE]
```

| Option | Meaning |
|---|---|
| `--plain` (default) | Summary + a per-repo block for repos with findings |
| `--table` | Markdown table, one row per repo with findings |
| `--json` | Structured output for every scanned repo |
| `--output FILE` | Write the report to a file instead of stdout |

Counts that are unavailable (no access / feature off) show as `N/A` in text and `null` in JSON;
`0` means accessible with nothing open.

Security JSON retains the existing `dependabot_alerts` and `code_scanning_alerts` totals and adds
`dependabot_alerts_by_severity`, `code_scanning_alerts_by_security_severity`, and
`code_scanning_alerts_by_rule_severity`. Security breakdowns use `critical`, `high`, `medium`,
`low`, and `other`; diagnostic rule breakdowns use `error`, `warning`, `note`, and `other`.
Dependabot `moderate` normalizes to `medium`. Code scanning uses a security severity when present,
otherwise its diagnostic rule severity, so the two code-scanning breakdowns sum to the unchanged
total. A breakdown is `null` when its paired metric is unavailable. Secret-scanning remains
total-only because GitHub provides no severity for its alerts.
Dependabot security results also include the oldest alert `created_at` for each severity; empty
severity categories are `null`, and collection summaries use the oldest available alert across
repositories.

### `issues` — open issues and pull requests

Lists open **issues and pull requests** per repository, each tagged by `type` (`issue` or `pr`).
It also separately reports open Dependabot and other pull requests, with the number GitHub
considers merge-ready (`CLEAN`).

```bash
uvx ghbot --owner acme issues [--plain | --table | --json] [--labels] [--dates] [--output FILE]
```

| Option | Meaning |
|---|---|
| `--plain` (default) | Summary and per-repo PR metrics + `#<n> [<type>] <title>` lines |
| `--table` | One row per item, including Dependabot/other and merge-ready metric columns |
| `--json` | `repositories[]` with `open_item_count`, four PR count metrics, two oldest-creation timestamp metrics, JSON-only Dependabot PR detail, and an `items[]` array |
| `--labels` | Include GitHub labels (`+label` in plain, a `Labels` column in table, a `labels[]` array in JSON) |
| `--dates` | Include item creation date, time, and timezone abbreviation in plain/table output |
| `--output FILE` | Write the report to a file |

The summary splits `Open issues` and `Open PRs` and includes four PR metrics: Dependabot total and
merge-ready, plus other total and merge-ready. Plain/table omit repos with nothing open; JSON
includes every scanned repo. If the PR metrics cannot be fetched for any repository, the aggregate
is `N/A` in text or `null` in JSON; JSON also sets `pull_request_metrics_complete` to `false`.

JSON items always include `created_at`, `updated_at`, `url`, `author`, and `draft`, even without
`--dates`. Repository records also include oldest open Dependabot and other pull-request timestamps,
plus `dependabot_pull_requests`: detailed JSON records with number, URL, creation timestamp, draft
state, and merge readiness. `--dates` changes only human-readable output and converts GitHub's UTC
timestamps to the operator's local timezone.

### `drift` — commits since the latest stable release

Finds repositories whose configured default branch has commits newer than their latest published
stable GitHub release. Repositories without a stable release, or with no commits since it, are not
listed. For each reported repository, `drift` also indicates whether its GitHub Actions workflows
appear configured to publish to PyPI; this is configuration detection only and does not query PyPI.

```bash
uvx ghbot --owner acme drift [--plain | --table | --json] [--output FILE]
```

| Option | Meaning |
|---|---|
| `--plain` (default) | Summary + per-repository release, publication time, branch, commit count, and PyPI configuration |
| `--table` | Markdown table for repositories with commits since release |
| `--json` | Structured summary and reportable repositories; unknown PyPI configuration is `null` |
| `--output FILE` | Write the report to a file instead of stdout |

### `settings` — consequential repository configuration

Inventories configuration that affects repository governance and automation: merge and collaboration
settings, security-analysis features, default-branch classic protection, rulesets, and the names of
repository-level Actions variables and secrets. It does not expose secret values, variable values,
or ruleset bypass identities.

```bash
uvx ghbot --owner acme settings [--plain | --json] [--output FILE]
```

| Option | Meaning |
|---|---|
| `--plain` (default) | Detailed, per-repository settings inventory |
| `--json` | Structured settings report for every scanned repository |
| `--output FILE` | Write the report to a file instead of stdout |

Settings is intentionally standalone: it has no table format and is not included in `combo`.

### `release` — GitHub release inventory

Lists GitHub releases, including drafts but excluding prereleases by default, with its tag, optional title,
timestamps, lifecycle state, and author. With global `--verbose`, plain output also includes
release messages when present. Tag-only refs, release assets, and download metrics are excluded.

```bash
uvx ghbot --owner acme release [--plain | --table | --json] [--prerelease] [--limit N | --last] [--output FILE]
```

`--prerelease` includes prereleases, `--limit N` selects up to N matching releases per repository,
and `--last` selects the first matching release in GitHub's returned order. These options also
apply to the release section of `combo`.

### `activity` — repository maintenance activity

Reports commit and release recency, contributors, pull-request and issue lifecycles, Dependabot
maintenance signals, and bounded workflow health. `--since` and `--stale-days` default to 30 days.
Dependabot abandonment detection searches to `--depth 100` by default; `--depth 0` is unlimited.
Activity JSON and plain output include oldest-open, latest-merged, and latest-closed-without-merge
Dependabot PR timestamps. Workflow failures distinguish default, non-default, and unknown branch
metadata; non-default branches include PR branches without claiming every run belongs to a PR, and
missing branch metadata is not misclassified as non-default.

`--since` accepts ISO dates and date-times, rolling periods such as `7 days` or `2 months`,
calendar periods such as `last week` or `this year`, and `week to date`, `month to date` or
`year to date`. Dates and date-times without an offset use the system timezone. Calendar weeks
start on Monday; month and year subtraction clamps to the end of shorter months.

```console
uvx ghbot --owner acme activity [--plain | --table | --json] [--since TIMESTAMP] [--stale-days DAYS] [--depth N] [--output FILE]
```
Unavailable sections remain `null` in JSON with established availability metadata, while empty
lists indicate that the corresponding accessible setting has no entries.

### `combo` — combined repository posture

Runs every built-in mode with a report `combine_key` in one repository-discovery pass. Today this
combines `security`, `issues`, `drift`, `activity`, and `release`, in that order; `info` is intentionally excluded because
it has no collection report or `combine_key`. Plain and table output contain labelled sections for
each mode. JSON nests each standalone report schema under its mode name, for example
`{"security": {...}, "issues": {...}, "drift": {...}, "activity": {...}, "release": {...}}`.

To select reports explicitly, list them after the global options, or supply names in a
whitespace-separated file with `@FILE` (`@-` reads standard input):

```bash
uvx ghbot --owner acme activity settings release --table --depth 50 --last
uvx ghbot --owner acme @reports.txt --json
```

Options apply to selected reports that use them. With `--table`, a report without a table format,
such as settings, is shown as plain text. Standard input can supply either a repository list or a
report list in one invocation.

```bash
uvx ghbot --owner acme combo [--plain | --table | --json] [--labels] [--since TIMESTAMP] [--stale-days DAYS] [--depth N] [--prerelease] [--limit N | --last] [--output FILE]
```

`--since`, `--stale-days`, and `--depth` apply only to the activity section; omitted values use
that report's defaults.

| Option | Meaning |
|---|---|
| `--plain` (default) | Labelled summaries and repository details for each combined mode |
| `--table` | Labelled Markdown-table sections using each mode's established columns |
| `--json` | One object keyed by mode name, preserving each mode's JSON schema |
| `--labels` | Include labels in the nested/rendered issues report only |
| `--output FILE` | Write the complete combined report to a file instead of stdout |

### `info` — repository summary statistics

Gathers per-repository facts (description, languages, contributors, latest release, file count, open
PRs/issues, security alerts). These are collected and logged during the scan; `info` does not
currently render a stdout report.

## JSON schemas

The versioned schema resources have `$id` values. Reports themselves retain their established JSON
shapes; `$id` is not added to a report instance. The current resource identifiers are
`ghbot://schemas/security/1.1.json`, `ghbot://schemas/issues/1.0.json`,
`ghbot://schemas/drift/1.0.json`, `ghbot://schemas/settings/1.0.json`,
`ghbot://schemas/activity/1.1.json`, and `ghbot://schemas/release/1.0.json`. Installed resources describe current report output; consumers
that retain historical data also retain the matching schema resource.

Retrieve one installed schema from the command line by report identity or exact canonical ID:

```bash
ghbot --schema issues
ghbot --schema --id ghbot://schemas/issues/1.0.json
ghbot --schema --list
```

The command reads packaged resources locally through the public registry; it does not authenticate,
scan repositories, or dereference `ghbot:` IDs over the network. A report name selects its current
schema; `--id` selects an exact installed version. `--list` returns every installed current schema
as a JSON list of `name` and `id` values.

Library consumers resolve installed schemas through `ghbot.schemas`, rather than dereferencing the
custom URI:

```python
from ghbot.schemas import current_schema, schema_for_id, schema_ids

issues_schema = current_schema("issues")
schema = schema_for_id("ghbot://schemas/issues/1.0.json")
```

Combined output is dynamic composition. Validate each keyed section against its standalone schema.
Preload packaged resources into your validator's local registry; `ghbot` does not dereference
`ghbot:` IDs over the network:

```python
from referencing import Registry, Resource

registry = Registry().with_resources(
    (schema_id, Resource.from_contents(schema_for_id(schema_id)))
    for schema_id in schema_ids()
)
```

An optional additive field increments the schema ID's minor version. A removal, rename, type
change, or semantic change increments its major version. Consumers select the schema by the report
they requested, or use a known canonical ID; they must reject a schema major version they do not
support. Custom IDs are not dereferenced over the network.

For security repository metrics, an absent field means an unexpected failed scan did not produce a
value; `null` means the metric was attempted but unavailable; and `0` means it was fetched with no
findings.

Unavailable metrics include an `unavailable` entry with one of `not_found`, `forbidden`,
`disabled`, or `error`; plain and table output show `N/A (reason)`. A GitHub 404 may conceal a
private resource from an unauthorized token, while a non-rate-limit 403 is reported as
`forbidden`. Explicitly selected repositories that are missing, forbidden, or archived remain in
the output with a status and reason. After writing that report ghbot exits 8: expected repository
data is missing, so automation must not treat the scan as fully successful.

## Global options

Global options go **before** the command:

| Option | Meaning |
|---|---|
| `--owner <o>` | Owner(s) to scan; repeatable or comma-separated |
| `--concurrency <n>` | Max repositories processed at once (default 16) |
| `--max-rate-wait <s>` | Longest GitHub rate-limit wait to honour (default 120) |
| `--max-rate-limit-hits <n>` | Maximum distinct rate-limit episodes in one run (default 3) |
| `--config <path>` | Config file (see below) |
| `-e`, `--env` / `--no-env` | Read the API token from `GITHUB_API_TOKEN`, or override `env = true` to use `gh auth token` |
| `--verbose` / `--quiet` | Console log level: debug / warnings-only |
| `--log-file <path>` | Also write logs to a file |
| `--log-level <lvl>` | File log level: `trace`/`debug`/`info`/`warn`/`error` |
| `--log-json` | Structured JSON logs to the log file |
| `--requests` | Log HTTP request/response detail |

## Configuration

Options can be set in `ghbot.toml` (current directory) or `~/.config/ghbot/config.toml`. Some CLI flags override the file (notably `--owner`, `--concurrency`, `--log-file`, and `--log-json`); `--env` enables environment-token mode and `--no-env` disables it for one invocation.

```toml
owners = ["acme", "globex"]
concurrency = 16
max-rate-wait = 120
max-rate-limit-hits = 3
log-level = "info"
log-json = false
env = true  # use GITHUB_API_TOKEN instead of gh auth token
```

When GitHub rate-limits a run, ghbot pauses REST and GraphQL requests globally. Concurrent limits
join the same episode, and requests resume with up to five seconds of random jitter. GitHub retry
and reset timing is used when available; otherwise ghbot waits 60 seconds. If its rate-limit
policy is exhausted, JSON output is written with `complete: false`,
`abort_reason: "rate_limited"`, and `not_processed`; the command exits with status 4. Re-run those
repository names with `--repo` after the limit clears.

## How it works

```
authentication source
      ├─ `--env`, or `env = true` without `--no-env` ─► GITHUB_API_TOKEN
      └─ `--no-env`, or otherwise ────────────────────► gh auth token
      │
scan_repositories(owners)          discover each accessible non-archived repo
      │  DiscoveredRepository(owner, metadata, owner_type) stream
TaskPool (bounded concurrency)     one processor instance per repo, run in parallel
      │
Processor.run() ─► RepoResult      fetch via the GitHub API, return structured results
      │
report renderer                    plain / table / JSON
```

- **GitHub API** access goes through a single wrapper that maps HTTP failures to typed errors
  (not-found, rate-limit, transient) so processors handle them uniformly.
- **Resilience**: a failed step yields a partial result rather than aborting the run; rate limits
  abort the pool cleanly.

## License

MIT — see [LICENSE.md](LICENSE.md).
