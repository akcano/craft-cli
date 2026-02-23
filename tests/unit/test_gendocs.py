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

"""Unit tests for craft_cli.gendocs dataclasses."""

import argparse
import dataclasses

import jinja2.exceptions
import pytest
from craft_cli.dispatcher import BaseCommand
from craft_cli.gendocs import (
    ExampleInfo,
    FlagInfo,
    TemplateInfo,
    _extract_flags,
    _make_jinja_env,
)

# --- Tests for FlagInfo


def test_flag_info_construction():
    """Construct FlagInfo and verify all fields are readable."""
    fi = FlagInfo(
        name="--verbose", usage="Enable verbose output", default_value="false"
    )
    assert fi.name == "--verbose"
    assert fi.usage == "Enable verbose output"
    assert fi.default_value == "false"


# --- Tests for ExampleInfo


def test_example_info_construction():
    """Construct ExampleInfo and verify all fields are readable."""
    ei = ExampleInfo(info="Build the project", usage="myapp build")
    assert ei.info == "Build the project"
    assert ei.usage == "myapp build"


# --- Tests for TemplateInfo


def test_template_info_valid_construction():
    """Construct TemplateInfo with valid fields and verify all fields are readable."""
    ti = TemplateInfo(
        index_file_name="index.md",
        index_template="# Index\n",
        command_template="# {{ command_name }}\n",
    )
    assert ti.index_file_name == "index.md"
    assert ti.index_template == "# Index\n"
    assert ti.command_template == "# {{ command_name }}\n"


@pytest.mark.parametrize(
    ("index_file_name", "index_template", "command_template", "bad_field"),
    [
        ("", "tmpl", "cmd", "index_file_name"),
        ("file", "", "cmd", "index_template"),
        ("file", "tmpl", "", "command_template"),
    ],
)
def test_template_info_empty_field_raises(
    index_file_name, index_template, command_template, bad_field
):
    """Empty string for any TemplateInfo field raises ValueError naming that field."""
    with pytest.raises(ValueError, match=f"TemplateInfo.{bad_field} must not be empty"):
        TemplateInfo(
            index_file_name=index_file_name,
            index_template=index_template,
            command_template=command_template,
        )


def test_template_info_whitespace_only_raises():
    """Whitespace-only string for a TemplateInfo field raises ValueError."""
    with pytest.raises(
        ValueError, match="TemplateInfo.index_template must not be empty"
    ):
        TemplateInfo(
            index_file_name="file",
            index_template="   ",
            command_template="cmd",
        )


# --- Tests for frozen/hashable behavior across all three dataclasses


@pytest.mark.parametrize(
    "instance",
    [
        FlagInfo(name="--flag", usage="A flag", default_value="x"),
        ExampleInfo(info="An example", usage="cmd example"),
        TemplateInfo(
            index_file_name="idx.md",
            index_template="# Index",
            command_template="# Cmd",
        ),
    ],
)
def test_dataclasses_are_frozen(instance):
    """Assignment after construction raises FrozenInstanceError."""
    field_name = dataclasses.fields(instance)[0].name
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(instance, field_name, "new_value")


def test_dataclasses_support_equality():
    """Two instances constructed with equal args are equal."""
    assert FlagInfo("a", "b", "c") == FlagInfo("a", "b", "c")
    assert ExampleInfo("info", "usage") == ExampleInfo("info", "usage")
    assert TemplateInfo("idx.md", "# Index", "# Cmd") == TemplateInfo(
        "idx.md", "# Index", "# Cmd"
    )


def test_dataclasses_are_hashable():
    """Instances are usable as dict keys and set members."""
    fi = FlagInfo("--flag", "A flag", "x")
    ei = ExampleInfo("An example", "cmd example")
    ti = TemplateInfo("idx.md", "# Index", "# Cmd")

    s = {fi, ei}
    assert fi in s
    assert ei in s

    d = {ti: "value"}
    assert d[ti] == "value"


# ---------------------------------------------------------------------------
# Helper command classes for _extract_flags tests
# ---------------------------------------------------------------------------


class _BasicFlagCommand(BaseCommand):
    name = "basic"
    help_msg = "A basic command"
    overview = "Basic command overview."

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
        parser.add_argument("--output", metavar="FILE", help="Output file path")

    def run(self, parsed_args: argparse.Namespace) -> None:
        pass


class _PositionalCommand(BaseCommand):
    name = "positional"
    help_msg = "A command with a positional argument"
    overview = "Positional command overview."

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("target", help="The target")
        parser.add_argument("--verbose", action="store_true", help="Enable verbose output")

    def run(self, parsed_args: argparse.Namespace) -> None:
        pass


class _SuppressedCommand(BaseCommand):
    name = "suppressed"
    help_msg = "A command with a suppressed flag"
    overview = "Suppressed command overview."

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--visible", help="A visible flag")
        parser.add_argument("--hidden-flag", help=argparse.SUPPRESS)

    def run(self, parsed_args: argparse.Namespace) -> None:
        pass


class _EmptyCommand(BaseCommand):
    name = "empty"
    help_msg = "A command with no flags"
    overview = "Empty command overview."

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        pass

    def run(self, parsed_args: argparse.Namespace) -> None:
        pass


class _DefaultValueCommand(BaseCommand):
    name = "defaults"
    help_msg = "A command testing default values"
    overview = "Defaults command overview."

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--none-default", help="Defaults to None")
        parser.add_argument("--false-default", action="store_true", help="Defaults to False")
        parser.add_argument("--str-default", default="foo", help="Defaults to foo")
        parser.add_argument("--suppress-default", default=argparse.SUPPRESS, help="Suppress default")

    def run(self, parsed_args: argparse.Namespace) -> None:
        pass


class _ShortLongCommand(BaseCommand):
    name = "shortlong"
    help_msg = "A command with short and long options"
    overview = "Short/long command overview."

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")

    def run(self, parsed_args: argparse.Namespace) -> None:
        pass


# --- Tests for _extract_flags


def test_extract_flags_basic():
    """Basic flag extraction returns FlagInfo for each optional flag."""
    flags = _extract_flags(_BasicFlagCommand)
    names = [f.name for f in flags]
    assert "--verbose" in names
    assert "--output" in names
    assert len(flags) == 2

    verbose_flag = next(f for f in flags if f.name == "--verbose")
    assert verbose_flag.usage == "Enable verbose output"
    assert verbose_flag.default_value == "False"

    output_flag = next(f for f in flags if f.name == "--output")
    assert output_flag.usage == "Output file path"
    assert output_flag.default_value == ""


def test_extract_flags_positionals_skipped():
    """Positional arguments are not included in the result list."""
    flags = _extract_flags(_PositionalCommand)
    names = [f.name for f in flags]
    assert "target" not in names
    assert "--verbose" in names
    assert len(flags) == 1


def test_extract_flags_suppressed_skipped():
    """Flags with help=argparse.SUPPRESS are not included in the result list."""
    flags = _extract_flags(_SuppressedCommand)
    names = [f.name for f in flags]
    assert "--hidden-flag" not in names
    assert "--visible" in names
    assert len(flags) == 1


def test_extract_flags_no_help_flag():
    """The --help flag is not included in the result (add_help=False)."""
    flags = _extract_flags(_BasicFlagCommand)
    names = [f.name for f in flags]
    assert "--help" not in names


def test_extract_flags_empty():
    """A command with no flags returns an empty list."""
    flags = _extract_flags(_EmptyCommand)
    assert flags == []


def test_extract_flags_default_values():
    """Default values are formatted correctly: None -> '', SUPPRESS -> '', real values -> str."""
    flags = _extract_flags(_DefaultValueCommand)
    flag_map = {f.name: f for f in flags}

    assert flag_map["--none-default"].default_value == ""
    assert flag_map["--false-default"].default_value == "False"
    assert flag_map["--str-default"].default_value == "foo"
    assert flag_map["--suppress-default"].default_value == ""


def test_extract_flags_longest_option_string_as_name():
    """When a flag has both short and long option strings, the longest is used as name."""
    flags = _extract_flags(_ShortLongCommand)
    assert len(flags) == 1
    assert flags[0].name == "--verbose"


# ---------------------------------------------------------------------------
# Tests for _make_jinja_env
# ---------------------------------------------------------------------------


def test_make_jinja_env_strict_undefined():
    """Rendering a template with a missing variable raises UndefinedError."""
    env = _make_jinja_env()
    template = env.from_string("Hello {{ missing_var }}!")
    with pytest.raises(jinja2.exceptions.UndefinedError):
        template.render()


def test_make_jinja_env_autoescape_false():
    """The environment has autoescape disabled."""
    env = _make_jinja_env()
    assert env.autoescape is False


def test_make_jinja_env_trim_and_lstrip_blocks():
    """The environment has trim_blocks and lstrip_blocks enabled."""
    env = _make_jinja_env()
    assert env.trim_blocks is True
    assert env.lstrip_blocks is True


def test_make_jinja_env_keep_trailing_newline():
    """The environment has keep_trailing_newline enabled."""
    env = _make_jinja_env()
    assert env.keep_trailing_newline is True


def test_make_jinja_env_indent_filter_all_lines():
    """The indent filter indents all lines including the first."""
    env = _make_jinja_env()
    result = env.filters["indent"]("line1\nline2", 4)
    assert result == "    line1\n    line2"


def test_make_jinja_env_indent_filter_single_line():
    """The indent filter indents a single line."""
    env = _make_jinja_env()
    result = env.filters["indent"]("single", 2)
    assert result == "  single"


def test_make_jinja_env_repeat_filter():
    """The repeat filter multiplies a string N times."""
    env = _make_jinja_env()
    assert env.filters["repeat"]("=", 5) == "====="
    assert env.filters["repeat"]("ab", 3) == "ababab"
