"""Ordered selection and option routing for combined reports."""

import asyncio
import sys
from pathlib import Path

import click

from ghbot.errors import FatalError
from ghbot.log import get_logger
from ghbot.modes import discover_modes
from ghbot.report_style import output_format, write_report
from ghbot.runner import run_combo

log = get_logger(__name__)


def _option_map():
    options = {}
    for mode in discover_modes():
        for param in mode.command.params:
            if isinstance(param, click.Option):
                for name in (*param.opts, *param.secondary_opts):
                    options.setdefault(name, param)
    command = click.Command("reports")
    help_option = command.get_help_option(click.Context(command))
    if help_option is not None:
        for name in help_option.opts:
            options.setdefault(name, help_option)
    return options


def split_arguments(arguments):
    """Separate report selectors from options without confusing option values for names."""
    option_map = _option_map()
    selectors, options = [], []
    index = 0
    while index < len(arguments):
        token = arguments[index]
        if token.startswith("-"):
            name = token.split("=", 1)[0]
            option = option_map.get(name)
            options.append(token)
            if option is not None and not option.is_flag and "=" not in token:
                index += 1
                if index >= len(arguments):
                    raise click.UsageError(f"Option {name} requires a value")
                options.append(arguments[index])
        else:
            selectors.append(token)
        index += 1
    return selectors, options


def resolve_selection(selectors):
    """Expand report lists and resolve reportable modes in input order."""
    names = []
    for source in selectors:
        if not source.startswith("@"):
            entries = [source]
        else:
            location = source[1:]
            if not location:
                raise click.UsageError("report list requires a path after @")
            try:
                data = (
                    sys.stdin.buffer.read().decode("utf-8-sig")
                    if location == "-"
                    else Path(location).read_text(encoding="utf-8-sig")
                )
            except (OSError, UnicodeDecodeError, ValueError, AttributeError) as error:
                raise click.UsageError(
                    f"unable to read report list: {location}"
                ) from error
            entries = data.split()
            if not entries:
                raise click.UsageError(f"report source contains no entries: {source}")
        names.extend(entries)
    available = {mode.name: mode for mode in discover_modes()}
    selected = []
    seen = set()
    for name in names:
        if name in seen:
            raise click.UsageError(f"duplicate report: {name}")
        seen.add(name)
        mode = available.get(name)
        if mode is None:
            raise click.UsageError(f"unknown report: {name}")
        if not callable(getattr(mode, "new_collection", None)):
            raise click.UsageError(f"report cannot be included: {name}")
        selected.append(mode)
    if not selected:
        raise click.UsageError("no reports selected")
    return tuple(selected)


def parse_options(modes, arguments, cfg):
    """Parse options with each applicable mode's own Click definitions."""
    option_map = _option_map()
    mode_args = {mode.name: [] for mode in modes}
    common = {"--plain", "--table", "--json", "--output", "--help"}
    output_args = []
    index = 0
    while index < len(arguments):
        token = arguments[index]
        name = token.split("=", 1)[0]
        option = option_map.get(name)
        if option is None:
            raise click.UsageError(f"unknown option: {name}")
        chunk = [token]
        if not option.is_flag and "=" not in token:
            index += 1
            chunk.append(arguments[index])
        if name in common:
            output_args.extend(chunk)
        else:
            matching = [
                mode
                for mode in modes
                if any(
                    name in (*p.opts, *p.secondary_opts)
                    for p in mode.command.params
                    if isinstance(p, click.Option)
                )
            ]
            if not matching:
                raise click.UsageError(f"option is unused by selected reports: {name}")
            for mode in matching:
                mode_args[mode.name].extend(chunk)
        index += 1

    class MultiReportCommand(click.Command):
        def format_help(self, ctx, formatter):
            super().format_help(ctx, formatter)
            for mode in modes:
                formatter.write_paragraph()
                formatter.write(
                    mode.command.get_help(
                        click.Context(mode.command, info_name=mode.name)
                    )
                )

    @click.command(cls=MultiReportCommand)
    @click.option("--plain", is_flag=True)
    @click.option("--table", is_flag=True)
    @click.option("--json", "json_format", is_flag=True)
    @click.option("--output", type=click.Path(dir_okay=False, path_type=Path))
    def common_options(plain, table, json_format, output):
        pass

    with common_options.make_context("reports", output_args) as context:
        values = context.params
        fmt = output_format(
            plain=values["plain"],
            table=values["table"],
            json_format=values["json_format"],
        )
        output = values["output"]
    options = {}
    for mode in modes:
        with mode.command.make_context(
            mode.name, mode_args[mode.name], obj={"cfg": cfg}
        ) as context:
            values = context.params
            mapped = {
                key.removeprefix("show_"): value
                for key, value in values.items()
                if key not in {"format_plain", "format_table", "format_json", "output"}
            }
            if mode.name == "release":
                if mapped.pop("last", False):
                    if mapped.get("limit") is not None:
                        raise click.UsageError("--last and --limit cannot be combined")
                    mapped["limit"] = 1
                mapped["verbose"] = cfg.get("verbose", False)
            mapped["format"] = (
                "plain"
                if fmt == "table"
                and not any(
                    "--table" in p.opts
                    for p in mode.command.params
                    if isinstance(p, click.Option)
                )
                else fmt
            )
            options[mode.name] = mapped
    return fmt, output, options


def run_reports(ctx, modes, arguments):
    fmt, output, options = parse_options(modes, arguments, ctx.obj["cfg"])
    try:
        report = asyncio.run(run_combo(ctx.obj["cfg"], modes, options))
    except FatalError as error:
        log.error(error.message)
        ctx.exit(error.exit_code)
    write_report(report.render(fmt), output)
    if report.exit_code == 4:
        log.error("rate limited; wrote incomplete report")
        ctx.exit(4)
    if report.exit_code == 8:
        log.error(
            "unavailable explicit repository; wrote report with missing expected data"
        )
        ctx.exit(8)
