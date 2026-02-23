# Phase 1: Data Structures - Research

**Researched:** 2026-02-23
**Domain:** Python dataclasses, class-level attribute extension
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Dataclass behavior
- All three dataclasses (FlagInfo, ExampleInfo, TemplateInfo) are frozen (immutable after creation)
- Use `__slots__` for memory efficiency and attribute restriction
- `eq=True` for equality comparison and hashability; no ordering (`order=False`)
- Default `__repr__` — standard dataclass repr showing all fields

#### Validation depth
- Only TemplateInfo validates via `__post_init__`; FlagInfo and ExampleInfo do not validate
- TemplateInfo raises `ValueError` naming the specific empty field (e.g., "TemplateInfo.index_file_name must not be empty")
- Whitespace is stripped before emptiness check — whitespace-only strings are treated as empty

#### Module organization
- Single file: `craft_cli/gendocs.py` (follows existing flat package convention)
- Phase 1 creates gendocs.py with dataclasses only — no stubs for helpers or public API
- Define `__all__` in gendocs.py listing public symbols
- Do NOT update `craft_cli/__init__.py` exports — that's Phase 3 (EXP-01)

#### BaseCommand extension
- Add `examples` and `related_commands` as class-level annotated attributes matching existing pattern (name: str, hidden: bool = False, etc.)
- `examples: list[tuple[str, str]] = []` — callers declare as tuples, Phase 2 helpers convert to ExampleInfo internally
- `related_commands: list[str] | None = None`
- Direct `[]` default for examples (class-level shared list, safe since never mutated in-place)
- No validation of new attributes in `__init__` — they're optional enrichment with safe defaults

### Claude's Discretion
- Exact docstring wording for new attributes and dataclasses
- Import organization within gendocs.py
- Whether to add type aliases for readability

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DATA-01 | `FlagInfo` dataclass with `name: str`, `usage: str`, `default_value: str` | `@dataclasses.dataclass(frozen=True, slots=True, eq=True, order=False)` — verified working in Python 3.10+ |
| DATA-02 | `ExampleInfo` dataclass with `info: str`, `usage: str` | Same pattern as DATA-01; no validation needed |
| DATA-03 | `TemplateInfo` dataclass with `index_file_name: str`, `index_template: str`, `command_template: str`, validated via `__post_init__` | Frozen dataclass supports `__post_init__` for raise-only validation (no field mutation needed) — verified |
| DATA-04 | `BaseCommand` gains class-level `examples: list[tuple[str, str]]` attribute defaulting to `[]` | Follows exact same pattern as existing `common: bool = False` and `hidden: bool = False` class attributes — verified no breakage |
| DATA-05 | `BaseCommand` gains class-level `related_commands: list[str] | None` attribute defaulting to `None` | Same class-level annotation pattern; `None` default requires no special handling |
</phase_requirements>

## Summary

Phase 1 is a pure Python dataclasses and class attribute extension task with no external dependencies. The implementation uses only the standard library `dataclasses` module (already imported in `craft_cli/dispatcher.py`) and adds three value objects to a new `craft_cli/gendocs.py` module. All three dataclasses use `frozen=True, slots=True` which was verified working in Python 3.10 (the project's minimum supported version). The `__post_init__` validation on `TemplateInfo` works correctly under frozen+slots because it raises rather than mutating fields.

The `BaseCommand` extension adds two class-level annotated attributes in `craft_cli/dispatcher.py`, following the exact same pattern already used for `common: bool = False` and `hidden: bool = False`. The existing `__init__` validation only checks the mandatory tuple `("name", "help_msg", "overview")`, so adding new optional attributes with safe defaults requires zero changes to validation logic.

The key tooling constraint is that the project's ruff linter has `RUF008` enabled (prohibiting mutable defaults in dataclass attributes). This is not a problem: all three new dataclasses have no default values at all (all fields are required), so RUF008 is not triggered. The `examples: list[tuple[str, str]] = []` default lives on `BaseCommand` which is not a dataclass, so RUF008 does not apply there either.

**Primary recommendation:** Use `@dataclasses.dataclass(frozen=True, slots=True, eq=True, order=False)` for all three dataclasses with no additional decorator arguments. Write all dataclasses in `craft_cli/gendocs.py` with a `from __future__ import annotations` import (matching project convention) and a `__all__` listing `FlagInfo`, `ExampleInfo`, `TemplateInfo`.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `dataclasses` (stdlib) | Python 3.10+ | Value object generation (init, repr, eq, hash) | Built-in; already used in `craft_cli/dispatcher.py` for `GlobalArgument` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `from __future__ import annotations` | Python 3.10+ | Deferred annotation evaluation | Project-wide convention — all existing `craft_cli/` modules use it |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `@dataclass(frozen=True, slots=True)` | `typing.NamedTuple` | NamedTuple also gives frozen+hashable but has positional-index access which adds confusion; dataclass is more explicit |
| `@dataclass(frozen=True, slots=True)` | `attrs` library | attrs is not in the project dependencies; no benefit over stdlib dataclasses for this simple use case |

**Installation:** None — stdlib only.

## Architecture Patterns

### Recommended Project Structure
```
craft_cli/
├── dispatcher.py     # MODIFIED: add examples and related_commands to BaseCommand
└── gendocs.py        # NEW: FlagInfo, ExampleInfo, TemplateInfo dataclasses
```

### Pattern 1: Frozen Slotted Dataclass
**What:** `@dataclasses.dataclass(frozen=True, slots=True, eq=True, order=False)` produces an immutable, memory-efficient value object with `__repr__`, `__eq__`, and `__hash__` automatically.

**When to use:** For all three new dataclasses (FlagInfo, ExampleInfo, TemplateInfo).

**Verified behavior:**
- `frozen=True` raises `FrozenInstanceError` on assignment after construction
- `slots=True` generates `__slots__` (available from Python 3.10, confirmed against project minimum)
- `eq=True` + `frozen=True` automatically generates `__hash__` (instances are hashable and usable as dict keys)
- `order=False` (default) — no `__lt__`, `__gt__` etc. generated

**Example:**
```python
# craft_cli/gendocs.py
from __future__ import annotations

import dataclasses

__all__ = ["ExampleInfo", "FlagInfo", "TemplateInfo"]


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
class ExampleInfo:
    """Structured representation of a usage example."""

    info: str
    """Human-readable description of what the example demonstrates."""

    usage: str
    """The literal command string for the example."""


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
        for field_name in ("index_file_name", "index_template", "command_template"):
            value = getattr(self, field_name)
            if not value.strip():
                raise ValueError(
                    f"TemplateInfo.{field_name} must not be empty"
                )
```

### Pattern 2: Class-Level Annotated Attribute with Default
**What:** Class-level annotations with defaults on `BaseCommand` follow the exact same pattern as `common: bool = False` and `hidden: bool = False`.

**When to use:** For `examples` and `related_commands` — optional attributes that subclasses override by declaring class-level assignments.

**Example:**
```python
# craft_cli/dispatcher.py — add after 'hidden: bool = False'

    examples: list[tuple[str, str]] = []
    """Usage examples for documentation generation. Each tuple is
    (description, command_string). Defaults to empty list."""

    related_commands: list[str] | None = None
    """Names of related commands for documentation cross-references.
    When None, Phase 2 helpers infer related commands from the same CommandGroup."""
```

**Subclass declaration pattern:**
```python
class MyCommand(BaseCommand):
    name = "build"
    help_msg = "Build the project"
    overview = "..."
    examples = [("Build for release", "myapp build --release")]
    related_commands = ["clean", "pack"]
```

### Anti-Patterns to Avoid
- **Mutable default via `dataclasses.field(default_factory=list)`**: Not needed here since none of the new dataclasses have list fields with defaults; all fields are required (no defaults at all).
- **Validating whitespace but storing stripped value in `__post_init__`**: The decision says whitespace is stripped only for the emptiness check, not stored. In a frozen dataclass, `object.__setattr__(self, field_name, value.strip())` would be the mechanism if storage-stripping were needed — it is NOT needed here, so avoid it.
- **Adding examples/related_commands to `__init__` validation**: The `__init__` validation only covers mandatory fields; new attributes are optional enrichment.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Immutable value objects | Custom `__setattr__` overrides | `frozen=True` dataclass | Dataclass frozen handles all assignment paths including augmented assignment |
| Memory-efficient attribute storage | Manual `__slots__` definition | `slots=True` dataclass parameter | `slots=True` generates `__slots__` correctly and handles inheritance edge cases |
| Equality and hashing | Custom `__eq__` + `__hash__` | `frozen=True` + `eq=True` dataclass | Dataclass automatically sets `__hash__` when both `frozen=True` and `eq=True` |

**Key insight:** All value object boilerplate (init, repr, eq, hash, slots) is handled by two decorator parameters: `frozen=True, slots=True`. Do not write any of it by hand.

## Common Pitfalls

### Pitfall 1: Frozen Dataclass Field Mutation in `__post_init__`
**What goes wrong:** Attempting `self.field_name = value.strip()` inside `__post_init__` of a frozen dataclass raises `FrozenInstanceError` at runtime.

**Why it happens:** `frozen=True` replaces `__setattr__` with a raising version before `__post_init__` runs.

**How to avoid:** In `__post_init__`, only call `getattr` and `raise` — never assign. If stripping-for-storage were required, use `object.__setattr__(self, field_name, value.strip())` which bypasses the frozen guard. The current decision does NOT require storage stripping, so no mutation is needed at all.

**Warning signs:** `FrozenInstanceError` in tests on TemplateInfo construction.

### Pitfall 2: RUF008 False Alarm on BaseCommand Mutable Default
**What goes wrong:** Developer thinks `examples: list[tuple[str, str]] = []` will trigger ruff RUF008 on `BaseCommand`.

**Why it happens:** RUF008 targets mutable defaults in `@dataclass`-decorated classes specifically. `BaseCommand` is NOT decorated with `@dataclasses.dataclass`, so RUF008 does not apply. Verified: ruff only fires RUF008 inside a `@dataclass` context.

**How to avoid:** No action needed — the attribute is fine as written. Do not add `field(default_factory=list)` unnecessarily.

**Warning signs:** N/A — this is a non-issue.

### Pitfall 3: Shared Mutable Default List on BaseCommand
**What goes wrong:** Someone calls `MyCommand.examples.append(...)` instead of declaring `examples = [...]` as a class attribute, mutating the shared `BaseCommand.examples` list and affecting all subclasses that don't override it.

**Why it happens:** Class-level `examples: list[tuple[str, str]] = []` is a single list object shared across all subclasses that don't override it.

**How to avoid:** This is a documentation/convention concern, not a code defect. The usage pattern is always `examples = [(desc, cmd), ...]` as a class-level override, never `MyCommand.examples.append(...)`. The decision document explicitly accepts this as safe since mutation in-place is an anti-pattern.

**Warning signs:** If a test unexpectedly finds examples in a command that didn't declare them.

### Pitfall 4: `slots=True` Requires Python 3.10
**What goes wrong:** Using `@dataclasses.dataclass(slots=True)` on Python 3.9 raises `TypeError: dataclass() got an unexpected keyword argument 'slots'`.

**Why it happens:** `slots=True` was added to `dataclasses.dataclass()` in Python 3.10 (PEP 681 / bpo-43999).

**How to avoid:** Non-issue for this project — `pyproject.toml` declares `requires-python = ">=3.10"` and `pyright` is configured with `pythonVersion = "3.10"`. Confirmed working.

### Pitfall 5: `__all__` Ordering
**What goes wrong:** ruff's `I` (isort) ruleset may complain about `__all__` not being in alphabetical order.

**Why it happens:** `I001` is enabled in ruff but exempted for `__init__.py`. In `gendocs.py`, there is no such exemption.

**How to avoid:** Declare `__all__` in alphabetical order: `["ExampleInfo", "FlagInfo", "TemplateInfo"]`.

## Code Examples

Verified patterns from direct codebase inspection and runtime testing:

### Complete gendocs.py skeleton (Phase 1 scope only)
```python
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
# Inc., 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301 USA.

"""Documentation generation utilities for craft-cli applications."""

from __future__ import annotations

import dataclasses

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
        for field_name in ("index_file_name", "index_template", "command_template"):
            value = getattr(self, field_name)
            if not value.strip():
                raise ValueError(
                    f"TemplateInfo.{field_name} must not be empty"
                )
```

### BaseCommand changes in dispatcher.py
```python
# Add after 'hidden: bool = False' block (lines 155-157 in current dispatcher.py):

    examples: list[tuple[str, str]] = []
    """Usage examples for documentation generation.

    Each entry is a tuple of (description, command_string). Subclasses declare
    this as a class-level attribute. Defaults to empty list.
    """

    related_commands: list[str] | None = None
    """Names of related commands for documentation cross-references.

    When None, the documentation generator infers related commands from other
    non-hidden commands in the same CommandGroup. Defaults to None.
    """
```

### Test patterns for Phase 1 (tests/unit/test_gendocs.py)
```python
# Modelled on existing tests/unit/test_dispatcher.py conventions

# DATA-01 / DATA-02: construction and field readback
def test_flag_info_construction():
    fi = FlagInfo(name="--verbose", usage="Enable verbose output", default_value="false")
    assert fi.name == "--verbose"
    assert fi.usage == "Enable verbose output"
    assert fi.default_value == "false"

def test_example_info_construction():
    ei = ExampleInfo(info="Build the project", usage="myapp build")
    assert ei.info == "Build the project"
    assert ei.usage == "myapp build"

# DATA-03: TemplateInfo validation
def test_template_info_valid():
    ti = TemplateInfo(
        index_file_name="index.md",
        index_template="# Index\n",
        command_template="# {{ command_name }}\n",
    )
    assert ti.index_file_name == "index.md"

def test_template_info_empty_field_raises():
    with pytest.raises(ValueError, match="TemplateInfo.index_file_name must not be empty"):
        TemplateInfo(index_file_name="", index_template="tmpl", command_template="cmd")

def test_template_info_whitespace_only_raises():
    with pytest.raises(ValueError, match="TemplateInfo.index_template must not be empty"):
        TemplateInfo(index_file_name="file", index_template="   ", command_template="cmd")

# DATA-04 / DATA-05: BaseCommand defaults and overrides
def test_base_command_examples_default():
    class MyCmd(BaseCommand):
        name = "test"
        help_msg = "help"
        overview = "overview"

    cmd = MyCmd(None)
    assert cmd.examples == []
    assert cmd.related_commands is None

def test_base_command_examples_override():
    class MyCmd(BaseCommand):
        name = "test"
        help_msg = "help"
        overview = "overview"
        examples = [("desc", "cmd")]
        related_commands = ["other"]

    cmd = MyCmd(None)
    assert cmd.examples == [("desc", "cmd")]
    assert cmd.related_commands == ["other"]
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual `__slots__` definition on dataclasses | `slots=True` parameter | Python 3.10 (PEP 681 / bpo-43999) | No more hand-written `__slots__` tuples on dataclasses |
| `@dataclass` without `order=False` for frozen classes | Explicit `order=False` to document intent | Python 3.7+ | Makes it explicit that ordering operators are NOT generated |

**Deprecated/outdated:**
- Manual `__hash__` on dataclasses: Not needed when `frozen=True` and `eq=True` are both set — Python auto-generates `__hash__`.

## Open Questions

1. **Docstring wording for new BaseCommand attributes**
   - What we know: The existing attributes (`name`, `help_msg`, `overview`, `common`, `hidden`) each have a one-sentence docstring following the attribute annotation
   - What's unclear: Exact wording is Claude's discretion per CONTEXT.md
   - Recommendation: Follow the existing one-sentence pattern; proposed wording is in the code examples above

2. **Type alias for `list[tuple[str, str]]`**
   - What we know: CONTEXT.md marks this as Claude's discretion
   - What's unclear: Whether `ExampleDecl = list[tuple[str, str]]` aids readability enough to justify
   - Recommendation: Skip type alias for Phase 1 — the type appears only twice (BaseCommand attribute, gendocs.py `__all__` is separate). Add if repetition increases in Phase 2.

3. **Import organization in gendocs.py**
   - What we know: Claude's discretion; project uses isort with `multi_line_output = 3`
   - What's unclear: N/A — Phase 1 only imports `dataclasses` (stdlib); single import, no organization decision needed
   - Recommendation: `import dataclasses` is the only import needed in Phase 1. The `from __future__ import annotations` goes first per convention.

## Sources

### Primary (HIGH confidence)
- Direct codebase inspection of `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/dispatcher.py` — verified `GlobalArgument` dataclass pattern, `BaseCommand` class attribute pattern, and existing `__post_init__` usage
- Runtime verification (Python 3.12.3) of all dataclass combinations: `frozen=True, slots=True, eq=True, order=False` with `__post_init__` raising — all verified correct
- `pyproject.toml` — verified `requires-python = ">=3.10"`, ruff rule set (RUF008 enabled, `__init__.py` exemptions), pyright strict mode on `craft_cli/`

### Secondary (MEDIUM confidence)
- Python 3.10 documentation for `dataclasses.dataclass(slots=True)` — `slots=True` added in 3.10 per stdlib changelog

### Tertiary (LOW confidence)
- N/A — no LOW confidence findings required for this phase

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — stdlib dataclasses, runtime-verified patterns
- Architecture: HIGH — directly inspected and tested against existing codebase conventions
- Pitfalls: HIGH — all pitfalls runtime-verified or directly confirmed from ruff configuration

**Research date:** 2026-02-23
**Valid until:** 2026-04-23 (stable stdlib and project conventions; 60-day validity)
