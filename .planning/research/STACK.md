# Stack Research

**Domain:** Template-driven CLI reference documentation generation in Python
**Researched:** 2026-02-23
**Confidence:** HIGH

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Jinja2 | 3.1.6 (locked), `>=3.1.5` (constraint) | Template rendering for command docs and index | Already a direct runtime dependency; `completion.py` sets the precedent; most capable Python template engine with filter extensibility; `Environment` API is stable and well-understood in this codebase |
| argparse (stdlib) | Python 3.10+ (stdlib) | Extract flag metadata from `BaseCommand.fill_parser()` | Already the project's argument parsing framework; `parser._actions` is the established internal access pattern used in both `dispatcher.py` and `completion/completion.py` |
| dataclasses (stdlib) | Python 3.10+ (stdlib) | `FlagInfo`, `ExampleInfo`, `TemplateInfo` context objects | `@dataclasses.dataclass` is the codebase's pattern for mutable value objects with optional fields; `NamedTuple` is used only for immutable, unextended data (`CommandGroup`) |
| pathlib (stdlib) | Python 3.10+ (stdlib) | `output_dir` handling in `gen_docs_tree` | Project-wide standard for path manipulation; `completion.py` uses `Path(__file__).parent` for template discovery |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `jinja2.Environment` | (same as Jinja2) | Central Jinja2 config object — registers custom filters, sets `undefined`, controls whitespace | Always: create one `Environment` per `gen_docs_tree()` call with `undefined=jinja2.StrictUndefined` and `autoescape=False` (S701 suppression via `# noqa: S701` because doc output is not HTML) |
| `jinja2.BaseLoader` subclass | (same as Jinja2) | Load templates supplied by the user as strings (not files) | Use `jinja2.BaseLoader` + `environment.from_string()` when `TemplateInfo` holds template content as strings, as in the gencodo design |
| `typing.NamedTuple` | stdlib | `CommandGroup` is already a NamedTuple — do NOT add more NamedTuples | Only reference: `CommandGroup` is frozen/structural; new gendocs data objects need optional fields with defaults, so use dataclasses instead |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| mypy 1.19.1 | Static type checking | `disallow_untyped_defs = true` for `craft_cli.*`; all new functions must be fully annotated; `from __future__ import annotations` required at top of `gendocs.py` |
| pyright (strict) | Secondary type checker | `strict = ["craft_cli"]` in pyproject.toml; `@dataclasses.dataclass` fields must have explicit types |
| ruff 0.14.9+ | Linting and format enforcement | `S701` rule flags `jinja2` usage without autoescape — add `# noqa: S701` on the `Environment()` call because doc output is intentionally unescaped text/markdown/reST |
| pytest 8.4.2 | Test runner | Tests go in `tests/unit/test_gendocs.py`; mock `BaseCommand.fill_parser` to control argparse actions |

## Installation

```bash
# No new runtime dependencies — Jinja2 is already declared in pyproject.toml:
# dependencies = [..., "jinja2>=3.1.5", ...]

# Jinja2 3.1.6 is already locked in uv.lock
# No uv add / pip install needed
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| `@dataclasses.dataclass` for `FlagInfo`, `ExampleInfo`, `TemplateInfo` | `typing.NamedTuple` | Only prefer `NamedTuple` for truly immutable, structurally-typed containers with no optional fields and no `__post_init__` logic (e.g., `CommandGroup` already is one) |
| `@dataclasses.dataclass` for `FlagInfo`, `ExampleInfo`, `TemplateInfo` | `typing.TypedDict` | `TypedDict` is for dict-shaped data crossing API/JSON boundaries; these are internal value objects passed to Jinja2, where attribute access (`flag.name`) is cleaner than dict access |
| `jinja2.Environment` with `undefined=StrictUndefined` | Default `Undefined` | Default silently renders undefined variables as empty string — unacceptable for docs generation where a missing key should fail fast; `StrictUndefined` raises `UndefinedError` on access |
| `jinja2.Environment.from_string()` for user-supplied template strings | `FileSystemLoader` + `get_template()` | `FileSystemLoader` is appropriate when templates live on disk at known paths (as in `completion.py`); for gendocs, templates are passed as strings inside `TemplateInfo`, so `from_string()` is correct |
| `argparse.ArgumentParser._actions` (same as existing code) | `sphinx-argparse`, `sphinx-click` | Those tools generate Sphinx RST from parsers for Sphinx pipelines; gendocs generates arbitrary template output, not Sphinx-specific markup. They are not appropriate as libraries here |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `sphinx-argparse` as a library dependency | It is a Sphinx extension, not a standalone metadata-extraction library; its API is not public and is coupled to Sphinx internals | `argparse.ArgumentParser._actions` directly — already the established project pattern (two files use it with `# noqa: SLF001`) |
| `sphinx-click` | Designed for Click-based CLIs, not argparse; entirely wrong abstraction | `argparse.ArgumentParser._actions` |
| `string.Template` | Python stdlib template engine; no filter/macro support, no loop control, no conditionals beyond basic substitution | `jinja2.Environment.from_string()` |
| `mako` | Additional runtime dependency; no existing usage in the Canonical craft ecosystem; Jinja2 already present | Jinja2 |
| `jinja2.FileSystemLoader` for `TemplateInfo` templates | Templates in `TemplateInfo` are strings passed by the caller, not files at known paths; `FileSystemLoader` would require writing them to disk first | `env.from_string(template_str)` |
| `autoescape=True` on the `Environment` | Jinja2 autoescape is for HTML output to prevent XSS; doc output is Markdown/reST plain text where `<`, `>`, `&` must be rendered literally | `autoescape=False` with `# noqa: S701` |
| `typing.NamedTuple` for `TemplateInfo` | `TemplateInfo` needs a `Validate()` equivalent (`__post_init__`) to catch empty fields; `NamedTuple` has no `__post_init__` | `@dataclasses.dataclass` |

## Stack Patterns by Variant

**If the user passes template content as strings (the `TemplateInfo` design):**
- Use `env.from_string(template_info.command_template)` and `env.from_string(template_info.index_template)`
- Because templates are caller-provided strings, not files on disk; this matches the gencodo design exactly

**If the user wants to supply template files on disk (future extension):**
- Use `jinja2.FileSystemLoader(directory)` + `env.get_template(name)`
- Because `FileSystemLoader` handles caching, mtime-based reloading, and multi-directory search; do not re-implement this

**If generating reST output (underlines):**
- Provide a built-in `repeat` filter: `env.filters["repeat"] = lambda s, n: s * n`
- Because reST headings require `len(command_name)` dashes/equals; the gencodo reference uses `repeat "-" .HeadingLen`; Jinja2 has no built-in for this

**If generating indented blocks (examples):**
- Provide a built-in `indent` filter or use Jinja2's built-in `indent` filter
- Jinja2 3.1+ has a built-in `indent(width, first=False, blank=False)` filter that handles this; no need to implement a custom one; the gencodo `indent` function is redundant in Jinja2

## Argparse Metadata Extraction Patterns

This section is the critical applied knowledge for gendocs implementation.

### How to extract flags from a command

```python
import argparse
from craft_cli.dispatcher import BaseCommand

def extract_flags(command_class: type[BaseCommand], app_config: dict | None) -> list[FlagInfo]:
    parser = argparse.ArgumentParser()
    cmd = command_class(app_config)
    cmd.fill_parser(parser)  # type: ignore[arg-type]  # same pattern as completion.py

    flags = []
    for action in parser._actions:  # noqa: SLF001
        # Skip the auto-added -h/--help action
        if action.help == argparse.SUPPRESS:
            continue
        # Only process optional arguments (flags/options), not positional
        if not action.option_strings:
            continue
        name = ", ".join(action.option_strings)  # e.g. "-v, --verbose"
        help_text = action.help or ""
        # action.default is the Python default value; convert to str for templates
        default_value = "" if action.default is None else str(action.default)
        flags.append(FlagInfo(name=name, usage=help_text, default_value=default_value))
    return flags
```

### Key argparse action attributes

| Attribute | Type | Notes |
|-----------|------|-------|
| `action.option_strings` | `list[str]` | Empty list for positional args; e.g. `["-v", "--verbose"]` for flags |
| `action.dest` | `str` | Internal variable name; use `action.metavar` if set for display |
| `action.metavar` | `str \| tuple \| None` | Display name for positional args; assert `isinstance(metavar, str)` (see dispatcher.py:400) |
| `action.help` | `str \| None` | The help string; `argparse.SUPPRESS` means "hide this argument" |
| `action.default` | `Any` | Python default value; `argparse.SUPPRESS == "==SUPPRESS=="` means no default in namespace |
| `action.choices` | `list \| None` | Valid values if constrained |
| `action.required` | `bool` | Whether argument is required |

### Filtering hidden arguments

```python
# HIDDEN is defined in helptexts.py as argparse.SUPPRESS = "==SUPPRESS=="
# Skip hidden arguments the same way HelpBuilder does:
if action.help is HIDDEN:  # identity check, same as helptexts.py
    continue
```

### Synopsis generation

```python
# Match gencodo's .Synopsis field (cobra's UseLine())
# craft-cli equivalent: reconstruct from command name + parser usage
usage = f"{appname} {command.name} [options]"
positional = [a for a in parser._actions if not a.option_strings]  # noqa: SLF001
if positional:
    usage += " " + " ".join(
        f"<{a.metavar or a.dest}>" for a in positional if a.help is not argparse.SUPPRESS
    )
# This matches the pattern in helptexts.py HelpBuilder.get_command_help()
```

## Python Typing Patterns for Context Objects

### `FlagInfo` — use `@dataclasses.dataclass`

```python
import dataclasses

@dataclasses.dataclass
class FlagInfo:
    """Metadata about a CLI flag for use in Jinja2 templates."""

    name: str         # Flag name(s), e.g. "-v, --verbose"
    usage: str        # Help text
    default_value: str  # String representation of default, "" if none
```

Rationale: Three plain fields, no defaults, mutable for easy construction. `@dataclasses.dataclass` is used for all similar value objects in `completion.py` (`CompGen`, `Arg`, `CommandMapping`).

### `ExampleInfo` — use `@dataclasses.dataclass`

```python
@dataclasses.dataclass
class ExampleInfo:
    """A structured example for use in Jinja2 templates."""

    info: str   # Human-readable description of the example
    usage: str  # The command line to run
```

Rationale: Mirrors gencodo's `ExampleInfo` struct. Two string fields, always both populated. Structured from the start (`BaseCommand.examples: list[tuple[str, str]]` is the source, no parsing needed).

### `TemplateInfo` — use `@dataclasses.dataclass` with `__post_init__` validation

```python
@dataclasses.dataclass
class TemplateInfo:
    """Jinja2 template configuration for gendocs output."""

    index_file_name: str     # Filename for the generated index
    index_template: str      # Jinja2 template string for the index
    command_template: str    # Jinja2 template string for individual commands

    def __post_init__(self) -> None:
        """Validate that all fields are non-empty."""
        for field_name in ("index_file_name", "index_template", "command_template"):
            if not getattr(self, field_name):
                raise ValueError(f"TemplateInfo.{field_name} cannot be empty")
```

Rationale: Validation logic in `__post_init__` mirrors gencodo's `Validate()` method. `NamedTuple` cannot have `__post_init__`.

### Type annotations — key patterns from this codebase

```python
from __future__ import annotations  # Required at top of file per codebase convention

import dataclasses
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from craft_cli.dispatcher import BaseCommand, CommandGroup

# Callable type for file_prepender (mirrors gencodo's filePrepender func)
FilePrepender = Callable[[str], str]

# Writer protocol — use IO[str] for the writer parameter
import io
def gen_docs(
    command: BaseCommand,
    writer: io.TextIOBase,
    template: TemplateInfo,
    appname: str,
    command_groups: list[CommandGroup],
) -> None: ...
```

## Jinja2 Environment Configuration for gendocs

```python
import jinja2

def _make_environment() -> jinja2.Environment:
    env = jinja2.Environment(  # noqa: S701
        # Doc output is not HTML; autoescape must be off
        autoescape=False,
        # Fail fast on undefined template variables — critical for doc generation
        undefined=jinja2.StrictUndefined,
        # Trim block-tag trailing newlines for cleaner output
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    # Built-in utility filters matching gencodo's funcMap
    env.filters["repeat"] = lambda s, n: s * n  # For reST underlines
    # NOTE: Jinja2 already has a built-in `indent` filter — no need to add one
    return env

# Render a template string with a context dict
def _render(env: jinja2.Environment, template_str: str, context: dict) -> str:
    template = env.from_string(template_str)
    return template.render(**context)
```

## Template Context Variables (Jinja2 equivalents of gencodo fields)

| Jinja2 Variable | Go Equivalent | Type | Description |
|-----------------|---------------|------|-------------|
| `ref` | `.Ref` | `str` | `"ref_" + command_name.replace(" ", "_")` |
| `command_name` | `.CommandName` | `str` | Full command path, e.g. `"myapp build"` |
| `short` | `.Short` | `str` | `command.help_msg` |
| `long` | `.Long` | `str` | `command.overview` (falls back to `short` if empty) |
| `synopsis` | `.Synopsis` | `str` | `"appname command_name [options] <pos_args>"` |
| `examples` | `.Examples` | `list[ExampleInfo]` | From `command.examples` |
| `flags` | `.Flags` | `list[FlagInfo]` | From `parser._actions` (options only) |
| `related_commands` | `.RelatedCommands` | `list[str]` | From `command.related_commands` or same-group inference |
| `heading_len` | `.HeadingLen` | `int` | `len(command_name)` for reST underlines |
| `appname` | N/A (gencodo derives from cobra) | `str` | Application name for synopsis |

**Index template context:**

| Jinja2 Variable | Go Equivalent | Type | Description |
|-----------------|---------------|------|-------------|
| `files` | `.Files` | `list[str]` | Sorted list of generated filenames |

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| Jinja2 `>=3.1.5` (locked at 3.1.6) | Python 3.10, 3.12, 3.13, 3.14 | Jinja2 3.x supports Python 3.10+; `from_string()`, `Environment.filters`, `StrictUndefined` all stable since 2.x |
| Jinja2 3.1.6 | `jinja2.StrictUndefined` | Available since Jinja2 2.0; behaviour unchanged in 3.x |
| Jinja2 3.1.6 | Built-in `indent` filter | Available since Jinja2 2.7; no need for a custom `indent` filter |
| argparse `_actions` | Python 3.10–3.14 | Private attribute; flagged by `SLF001` ruff rule; use `# noqa: SLF001` as done in `completion.py:226` and `dispatcher.py:390`. Pattern is stable across CPython versions and already accepted in this codebase |
| `@dataclasses.dataclass` | Python 3.10+ | Available since Python 3.7; `__post_init__` supported from the start |

## Sources

- `/websites/jinja_palletsprojects_en_stable` — `Environment` constructor parameters, `filters` dict, `BaseLoader`, `from_string()`, `StrictUndefined`, built-in `indent` filter, `StrictUndefined` API
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/completion/completion.py` — Existing Jinja2 `Environment` instantiation pattern, `parser._actions` usage, `@dataclasses.dataclass` patterns
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/dispatcher.py` — `parser._actions` metadata extraction (`action.option_strings`, `action.help`, `action.dest`, `action.metavar`), `NamedTuple` vs `dataclass` usage
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/helptexts.py` — `argparse.SUPPRESS` / `HIDDEN` identity-check pattern for filtering hidden arguments
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/pyproject.toml` — Jinja2 `>=3.1.5` constraint, `S701` ruff rule (jinja2 without autoescape), mypy/pyright strict settings
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/uv.lock` — Confirmed Jinja2 3.1.6 locked
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/../gencodo/gencodo.go` — Reference implementation: `FlagInfo`, `ExampleInfo`, `TemplateInfo` structs, `funcMap` with `indent`/`repeat`/`replaceSpaces`, template context field names and types
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/../gencodo/examples/command.md` and `command.rst` — Canonical template examples showing `repeat`, `indent`, conditional blocks
- Python 3.10 runtime introspection of `argparse.Action` attributes — confirmed `option_strings`, `dest`, `metavar`, `help`, `default`, `choices`, `required` field names and types

---
*Stack research for: template-driven CLI reference documentation generation (craft_cli/gendocs.py)*
*Researched: 2026-02-23*
