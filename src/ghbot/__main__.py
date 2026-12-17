import sys
from importlib.metadata import version
from pathlib import Path

import click

from ghbot.combo import combo
from ghbot.config import DEFAULTS, load_config
from ghbot.log import configure, get_logger
from ghbot.modes import discover_modes
from ghbot.multi import resolve_selection, run_reports, split_arguments
from ghbot.schema import schema

log = get_logger(__name__)

_SCHEMA_SENTINEL = "__schema__"
_MULTI_SENTINEL = "__multi_reports__"


@click.command()
@click.pass_context
def _multi_reports(ctx: click.Context) -> None:
    modes, options = ctx.find_root().meta["multi_reports"]
    run_reports(ctx, modes, options)


class SchemaDispatchGroup(click.Group):
    """Route a leading schema invocation without registering a schema command."""

    def format_help(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        super().format_help(ctx, formatter)
        formatter.write_paragraph()
        formatter.write(
            "Schema retrieval:\n"
            "  ghbot --schema REPORT\n"
            "  ghbot --schema --id TEXT\n"
            "  ghbot --schema --list"
        )

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        if args and args[0] == "--schema":
            ctx.meta["schema_args"] = args[1:]
            return super().parse_args(ctx, [_SCHEMA_SENTINEL])
        remaining = super().parse_args(ctx, args)
        command_args = [*ctx._protected_args, *ctx.args]
        if command_args and (
            command_args[0].startswith("@")
            or self.get_command(ctx, command_args[0]) is not None
            and command_args[0] != "combo"
        ):
            selectors, options = split_arguments(command_args)
            if len(selectors) > 1 or (selectors and selectors[0].startswith("@")):
                if selectors.count("@-") > 1:
                    raise click.UsageError(
                        "report standard input may be selected only once"
                    )
                if "@-" in selectors and "@-" in ctx.params.get("repositories", ()):
                    raise click.UsageError(
                        "standard input can supply repositories or reports, not both"
                    )
                ctx.meta["multi_reports"] = (resolve_selection(selectors), options)
                ctx._protected_args = [_MULTI_SENTINEL]
                ctx.args = []
        return remaining

    def get_command(self, ctx: click.Context, cmd_name: str) -> click.Command | None:
        if cmd_name == _SCHEMA_SENTINEL and "schema_args" in ctx.meta:
            return schema
        if cmd_name == _MULTI_SENTINEL and "multi_reports" in ctx.meta:
            return _multi_reports
        return super().get_command(ctx, cmd_name)

    def invoke(self, ctx: click.Context) -> object:
        if (schema_args := ctx.meta.get("schema_args")) is not None:
            return schema.main(
                args=schema_args,
                prog_name=f"{ctx.info_name} --schema",
                standalone_mode=False,
            )
        return super().invoke(ctx)


def _split_owners(
    ctx: click.Context, _param: click.Parameter, value: tuple[str, ...]
) -> tuple[str, ...]:
    return tuple(
        owner
        for item in value
        for owner in (o.strip() for o in item.split(","))
        if owner
    )


def _deduplicate_owners(owners: list[str]) -> list[str]:
    unique: dict[str, str] = {}
    for owner in owners:
        key = owner.casefold()
        if key in unique:
            log.warning("Duplicate owner skipped: %s", owner)
            continue
        unique[key] = owner
    return list(unique.values())


def _repository_entries(values: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(
        entry.strip() for value in values for entry in value.split(",") if entry.strip()
    )


def _repository_list_entries(text: str) -> tuple[str, ...]:
    entries: list[str] = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        entries.extend(_repository_entries((line,)))
    return tuple(entries)


def _repository_source_entries(source: str) -> tuple[str, ...]:
    if not source.startswith("@"):
        entries = _repository_entries((source,))
    else:
        location = source[1:]
        if not location:
            raise click.UsageError("repository list requires a path after @")
        try:
            if location == "-":
                data = sys.stdin.buffer.read().decode("utf-8-sig")
            else:
                data = Path(location).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError, ValueError, AttributeError) as error:
            raise click.UsageError(
                f"unable to read repository list: {location}"
            ) from error
        entries = _repository_list_entries(data)
    if not entries:
        raise click.UsageError(f"repository source contains no entries: {source}")
    return entries


def _resolve_explicit_repositories(
    owners: list[str], repositories: tuple[str, ...]
) -> tuple[tuple[str, str], ...] | None:
    if not repositories:
        return None
    if repositories.count("@-") > 1:
        raise click.UsageError(
            "standard input may be selected only once with --repo @-"
        )

    candidates: dict[str, tuple[str, str]] = {}
    for entry in (
        entry for source in repositories for entry in _repository_source_entries(source)
    ):
        if "@" in entry:
            raise click.UsageError(f"invalid repository: {entry}")
        parts = [part.strip() for part in entry.split("/")]
        if len(parts) == 1:
            if not owners:
                raise click.UsageError(f"repository requires an owner: {entry}")
            expanded = ((owner, parts[0]) for owner in owners)
        elif len(parts) == 2 and all(parts):
            expanded = ((parts[0], parts[1]),)
        else:
            raise click.UsageError(f"invalid repository: {entry}")

        for owner, repo in expanded:
            key = f"{owner}/{repo}".casefold()
            if key in candidates:
                log.warning(
                    "Duplicate repository selection skipped: %s/%s", owner, repo
                )
                continue
            candidates[key] = (owner, repo)
    return tuple(candidates.values())


@click.group(cls=SchemaDispatchGroup)
@click.version_option(version("ghbot"))
@click.option("--config", default=None, help="Config file path")
@click.option("--verbose", is_flag=True, default=False, help="Console log level: debug")
@click.option("--quiet", is_flag=True, default=False, help="Console log level: warn")
@click.option("--log-file", default=None, help="Write logs to file")
@click.option(
    "-e",
    "--env/--no-env",
    "use_environment_token",
    default=None,
    help="Read API token from GITHUB_API_TOKEN (or use gh with --no-env)",
)
@click.option(
    "--log-level",
    default="info",
    show_default=True,
    type=click.Choice(
        ["trace", "debug", "info", "warn", "error"], case_sensitive=False
    ),
    help="Log level for --log-file destination",
)
@click.option(
    "--log-json",
    is_flag=True,
    default=False,
    help="Structured JSON logging for --log-file",
)
@click.option(
    "--requests",
    is_flag=True,
    default=False,
    help="Enable HTTP request/response detail logging (ghbot.requests logger)",
)
@click.option(
    "--owner",
    multiple=True,
    callback=_split_owners,
    help="Owner(s) to target: --owner owner1,owner2 or repeated --owner flags",
)
@click.option(
    "--repo",
    "repositories",
    multiple=True,
    help="Repository names, @FILE, or @- for standard input; repeatable",
)
@click.option(
    "--concurrency",
    default=None,
    type=int,
    help="Max concurrent repository tasks (default: 16)",
)
@click.option(
    "--max-rate-wait",
    type=click.IntRange(min=0),
    default=None,
    help="Longest rate-limit wait to honour in seconds",
)
@click.option(
    "--max-rate-limit-hits",
    type=click.IntRange(min=0),
    default=None,
    help="Maximum rate-limit episodes to recover from",
)
@click.pass_context
def cli(
    ctx: click.Context,
    config: str | None,
    verbose: bool,
    quiet: bool,
    log_file: str | None,
    use_environment_token: bool | None,
    log_level: str,
    log_json: bool,
    requests: bool,
    owner: tuple[str, ...],
    repositories: tuple[str, ...],
    concurrency: int | None,
    max_rate_wait: int | None,
    max_rate_limit_hits: int | None,
) -> None:
    ctx.ensure_object(dict)
    cfg = {**DEFAULTS}
    cfg.update(load_config(config))
    if owner:
        cfg["owners"] = list(owner)
    elif isinstance(cfg.get("owners"), str):
        cfg["owners"] = [
            owner for item in cfg["owners"].split(",") if (owner := item.strip())
        ]
    cfg["owners"] = _deduplicate_owners(cfg["owners"])
    if log_file:
        cfg["log-file"] = log_file
    if use_environment_token is not None:
        cfg["env"] = use_environment_token
    if log_json:
        cfg["log-json"] = log_json
    if concurrency is not None:
        cfg["concurrency"] = concurrency
    if max_rate_wait is not None:
        cfg["max-rate-wait"] = max_rate_wait
    if max_rate_limit_hits is not None:
        cfg["max-rate-limit-hits"] = max_rate_limit_hits
    for name in ("max-rate-wait", "max-rate-limit-hits"):
        value = cfg[name]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise click.UsageError(f"{name} must be a non-negative integer")
    cfg["explicit_repositories"] = _resolve_explicit_repositories(
        cfg["owners"], repositories
    )
    console_level = "debug" if verbose else "warn" if quiet else "info"
    cfg["verbose"] = verbose
    configure(
        console_level=console_level,
        log_file=cfg.get("log-file"),
        log_level=cfg.get("log-level", log_level),
        json_format=cfg.get("log-json", False),
        requests=requests,
    )
    ctx.obj["cfg"] = cfg


for mode in discover_modes():
    cli.add_command(mode.command)
cli.add_command(combo)


if __name__ == "__main__":
    cli()
