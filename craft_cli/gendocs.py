# Copyright 2021-2022 Canonical Ltd.
#
# This program is free software; you can redistribute it and/or
# modify it under the terms of the GNU Lesser General Public
# License version 3 as published by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
# Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this program; if not, write to the Free Software Foundation,
# Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301, USA.

"""Documentation generation utilities for craft-cli applications."""

from __future__ import annotations

import argparse
import dataclasses

from jinja2 import Environment, StrictUndefined
from jinja2.filters import do_indent

from craft_cli.dispatcher import BaseCommand

__all__ = ["ExampleInfo", "FlagInfo", "TemplateInfo"]


@dataclasses.dataclass(frozen=True, slots=True, eq=True, order=False)
class ExampleInfo:
    """Structured representation of a usage example."""

    info: str
    """Human-readable description of what the example demonstrates."""

    usage: str
    """The literal command string for the example."""


@dataclasses.dataclass(frozen=True, slots=True, eq=True, order=False)
class FlagInfo:
    """Structured representation of a single CLI flag."""

    name: str
    """The flag name as it appears on the command line (e.g., '--verbose')."""

    usage: str
    """One-line description of the flag's purpose."""

    default_value: str
    """The default value shown in documentation."""


@dataclasses.dataclass(frozen=True, slots=True, eq=True, order=False)
class TemplateInfo:
    """Jinja2 template configuration for documentation generation."""

    index_file_name: str
    """Output filename for the index document."""

    index_template: str
    """Jinja2 template string for the index document."""

    command_template: str
    """Jinja2 template string for per-command documents."""

    def __post_init__(self) -> None:
        """Validate that no field is empty or whitespace-only."""
        for field_name in ("index_file_name", "index_template", "command_template"):
            value = getattr(self, field_name)
            if not value.strip():
                raise ValueError(f"TemplateInfo.{field_name} must not be empty")


def _extract_flags(command_class: type[BaseCommand]) -> list[FlagInfo]:
    """Extract optional flags from a command class as FlagInfo objects.

    Creates an ArgumentParser with add_help=False, invokes fill_parser, then
    iterates over the parser's actions to collect optional flags (those with
    option_strings). Positional arguments and suppressed flags are excluded.
    """
    parser = argparse.ArgumentParser(prog=command_class.name, add_help=False)
    command_class(None).fill_parser(parser)
    flags: list[FlagInfo] = []
    for action in parser._actions:  # noqa: SLF001
        if not action.option_strings:
            continue  # skip positionals
        if action.help == argparse.SUPPRESS:
            continue  # skip suppressed
        name = max(action.option_strings, key=len)
        usage = action.help or ""
        if action.default is None or action.default is argparse.SUPPRESS:
            default = ""
        else:
            default = str(action.default)
        flags.append(FlagInfo(name=name, usage=usage, default_value=default))
    return flags


def _make_jinja_env() -> Environment:
    """Create a configured Jinja2 Environment for documentation generation.

    Returns an Environment with:
    - StrictUndefined: missing template variables raise UndefinedError
    - autoescape=False: safe for plain-text/Markdown output
    - trim_blocks=True, lstrip_blocks=True: cleaner template formatting
    - keep_trailing_newline=True: preserves trailing newlines in output
    - indent filter: indents all lines including the first (unlike Jinja2 default)
    - repeat filter: repeats a string N times
    """
    env = Environment(
        autoescape=False,  # noqa: S701 - intentional for doc generation, not HTML
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )

    def _indent(s: str, width: int = 4, *, blank: bool = False) -> str:
        return do_indent(s, width=width, first=True, blank=blank)

    def _repeat(s: str, n: int) -> str:
        return s * n

    env.filters["indent"] = _indent
    env.filters["repeat"] = _repeat
    return env
