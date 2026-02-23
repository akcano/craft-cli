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

import dataclasses

import pytest
from craft_cli.gendocs import ExampleInfo, FlagInfo, TemplateInfo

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
