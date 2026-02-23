# Architecture Research

**Domain:** Template-driven doc generator integrating with an argparse-based Python CLI framework
**Researched:** 2026-02-23
**Confidence:** HIGH

## Standard Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Caller / Build Script                        │
│  (invokes gen_docs_tree() with appname, command_groups, templates)   │
└───────────────────────────────────┬─────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        craft_cli/gendocs.py                          │
│                                                                      │
│  ┌──────────────┐   ┌─────────────────┐   ┌──────────────────────┐  │
│  │  TemplateInfo │   │  gen_docs()     │   │  gen_docs_tree()     │  │
│  │  (dataclass) │   │  (single cmd)   │   │  (whole tree)        │  │
│  └──────────────┘   └────────┬────────┘   └─────────┬────────────┘  │
│                              │                       │               │
│  ┌──────────────┐   ┌────────▼────────┐   ┌─────────▼────────────┐  │
│  │  FlagInfo    │   │ _extract_flags() │   │ _collect_commands()  │  │
│  │  (dataclass) │   │ (via argparse)  │   │ (from CommandGroups)  │  │
│  └──────────────┘   └─────────────────┘   └──────────────────────┘  │
│                                                                      │
│  ┌──────────────┐   ┌──────────────────────────────────────────────┐ │
│  │  ExampleInfo │   │  _build_template_context() → dict            │ │
│  │  (dataclass) │   │  (ref, command_name, short, long, synopsis,  │ │
│  └──────────────┘   │   examples, flags, related_commands,         │ │
│                     │   heading_len, appname)                       │ │
│                     └──────────────────┬─────────────────────────── │ │
│                                        │                            │ │
│                     ┌──────────────────▼─────────────────────────┐ │ │
│                     │    jinja2.Environment + template.render()   │ │ │
│                     └──────────────────┬───────────────────────── │ │ │
│                                        │                           │ │
└────────────────────────────────────────┼───────────────────────────┘
                                         │
                       ┌─────────────────▼──────────────────┐
                       │        IO: writer / Path on disk    │
                       │   (per-command files + index file)  │
                       └────────────────────────────────────┘
```

```
┌──────────────────────────────────────────────────────────────────┐
│                    craft_cli/dispatcher.py  (unchanged)           │
│                                                                   │
│  BaseCommand (class attributes gendocs reads):                    │
│    name: str          help_msg: str       overview: str           │
│    common: bool       hidden: bool                                │
│  NEW (optional class attributes, default values only):           │
│    examples: list[tuple[str, str]]  = []   (class-level default)  │
│    related_commands: list[str] | None = None                      │
│                                                                   │
│  CommandGroup(NamedTuple):                                        │
│    name: str                                                      │
│    commands: Sequence[type[BaseCommand]]                          │
│    ordered: bool                                                  │
└──────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| `TemplateInfo` | Carries index filename, index template string, and command template string; validated before use | `@dataclasses.dataclass` with a `validate()` method raising `ValueError` on empty fields |
| `FlagInfo` | Immutable record for one argparse flag: name, usage string, default value | `@dataclasses.dataclass(frozen=True)` or `NamedTuple` |
| `ExampleInfo` | Immutable record for one structured example: description and command line | `@dataclasses.dataclass(frozen=True)` or `NamedTuple` |
| `gen_docs()` | Renders a single command to any `IO[str]` writer using the command template | Module-level function; instantiates a plain `argparse.ArgumentParser`, calls `command.fill_parser()`, extracts flags, builds context dict, calls Jinja2 |
| `gen_docs_tree()` | Iterates all non-hidden commands across all groups, calls `gen_docs()` per command, then renders the index | Module-level function; writes to `pathlib.Path` output directory; optional `file_prepender` for frontmatter |
| `_build_template_context()` | (internal) Converts a `BaseCommand` instance plus extracted flag list into the Jinja2 context dict | Private helper called by `gen_docs()`; returns a typed `dict[str, Any]` |
| `_extract_flags()` | (internal) Instantiates `argparse.ArgumentParser`, calls `fill_parser()`, walks `parser._actions` to produce `list[FlagInfo]` | Private helper; mirrors the pattern used in `craft_cli/completion/completion.py` |
| `_infer_related()` | (internal) Given a command name and the full list of command groups, returns sibling command names from the same group | Private helper; used when `BaseCommand.related_commands is None` |
| Jinja2 `Environment` | Template rendering with custom filters (`indent`, `repeat`, `replace_spaces`) | `jinja2.Environment(undefined=jinja2.StrictUndefined)` constructed inside `gen_docs()` or `gen_docs_tree()`; no filesystem loader needed (templates are passed as strings) |
| `craft_cli/__init__.py` | Public API surface for consumers | Add `from .gendocs import ExampleInfo, FlagInfo, TemplateInfo, gen_docs, gen_docs_tree` and extend `__all__` |

## Recommended Project Structure

```
craft_cli/
├── gendocs.py           # New module: all gendocs logic in one file
│                        # Exports: gen_docs, gen_docs_tree, TemplateInfo, FlagInfo, ExampleInfo
├── dispatcher.py        # Unchanged except two new class-level attrs on BaseCommand
├── __init__.py          # Extended __all__ with five new public symbols
└── completion/          # Existing Jinja2 usage — precedent for gendocs approach
    └── completion.py    # Reference: argparse extraction pattern (fill_parser on plain ArgumentParser)

tests/
└── unit/
    └── test_gendocs.py  # New: full coverage for gen_docs, gen_docs_tree, dataclasses, filters
```

### Structure Rationale

- **Single `gendocs.py` module:** The feature is self-contained. Spreading across a subpackage adds navigation overhead without benefit; the completion subpackage is a subpackage only because it bundles a Jinja2 template file (`bash_completion.sh.j2`) that must ship as a package resource. `gendocs` has no bundled template files — templates are caller-supplied strings.
- **No changes to `dispatcher.py` internals:** The two new `BaseCommand` class attributes (`examples`, `related_commands`) are pure additions with default values. `BaseCommand.__init__()` only validates `name`, `help_msg`, `overview`; the new attributes are never mandatory and require no new validation code there.
- **Single test file:** Mirrors the existing pattern (`test_dispatcher.py`, `test_completion.py`, `test_help.py` — one file per module).

## Architectural Patterns

### Pattern 1: Metadata Extraction via `fill_parser()` on a Plain `ArgumentParser`

**What:** `gendocs` instantiates a bare `argparse.ArgumentParser()` (not `_CustomArgumentParser`) and calls `command_class(None).fill_parser(parser)` to populate it, then walks `parser._actions` to build `FlagInfo` objects.

**When to use:** Whenever you need to introspect a command's flags without actually dispatching a CLI invocation. The completion module uses exactly this approach.

**Trade-offs:** Requires instantiating the command with `config=None`; commands that crash in `__init__` before reaching `fill_parser` are not handled. Acceptable in practice because `BaseCommand.__init__` only validates mandatory string attributes.

**Example (mirrors completion.py lines 221-226):**
```python
import argparse
from craft_cli.dispatcher import BaseCommand

def _extract_flags(cmd_class: type[BaseCommand]) -> list[FlagInfo]:
    parser = argparse.ArgumentParser()
    cmd = cmd_class(None)
    cmd.fill_parser(parser)  # type: ignore[arg-type]
    flags = []
    for action in parser._actions:  # noqa: SLF001
        if action.option_strings and action.help != argparse.SUPPRESS:
            flags.append(FlagInfo(
                name=", ".join(action.option_strings),
                usage=action.help or "",
                default_value=str(action.default) if action.default is not None else "",
            ))
    return flags
```

### Pattern 2: Template Context as a Plain Dict

**What:** All data assembled by `gen_docs()` is packed into a plain `dict[str, Any]` and passed to `jinja2.Template.render(**context)`. No custom class wraps the context.

**When to use:** Single rendering path, no need to pass context between different objects. A dict keeps the interface obvious and matches gencodo's Go struct approach directly.

**Trade-offs:** Less type-safety than a TypedDict, but simpler. A `TypedDict` could be introduced later without breaking callers.

**Example:**
```python
context = {
    "ref": "ref_" + command_name.replace(" ", "_"),
    "command_name": command_name,
    "short": cmd.help_msg,
    "long": cmd.overview or cmd.help_msg,
    "synopsis": f"{appname} {cmd.name} [options]",
    "examples": [ExampleInfo(info=d, usage=u) for d, u in getattr(cmd, "examples", [])],
    "flags": _extract_flags(cmd_class),
    "related_commands": _resolve_related(cmd, command_groups),
    "heading_len": len(command_name),
    "appname": appname,
}
```

### Pattern 3: Jinja2 Environment with `StrictUndefined` and Custom Filters

**What:** The `jinja2.Environment` is constructed with `undefined=jinja2.StrictUndefined` so that any typo in a template variable name raises an error immediately rather than silently rendering empty string. Custom filters `indent(n)` and `repeat(char, n)` are registered on the environment.

**When to use:** Any template-driven output where missing variables indicate a bug in either the template or the context-building code. This matches gencodo's `Option("missingkey=error")`.

**Trade-offs:** Callers cannot use undeclared variables in templates, which is the desired behaviour.

```python
env = jinja2.Environment(undefined=jinja2.StrictUndefined)
env.filters["indent"] = lambda s, n: s.replace("\n", "\n" + " " * n)
env.filters["repeat"] = lambda char, n: char * n
```

## Data Flow

### Command Metadata Flow into Template Context

```
type[BaseCommand]  (class, not instance)
    │
    ├── .name          ──────────────────────────────► command_name, ref, synopsis prefix
    ├── .help_msg      ──────────────────────────────► short
    ├── .overview      ──────────────────────────────► long (fallback to help_msg if empty)
    ├── .hidden        ──────────────────────────────► filter: skip hidden commands in gen_docs_tree
    ├── .examples      ──────────────────────────────► list[ExampleInfo] (structured, no parsing)
    └── .related_commands ───────────────────────────► list[str] or inferred from CommandGroup siblings
    │
    └── .fill_parser(argparse.ArgumentParser())
            │
            └── parser._actions ─────────────────────► list[FlagInfo]

list[CommandGroup]
    │
    ├── iterate commands ────────────────────────────► one gen_docs() call per non-hidden command
    └── sibling lookup ──────────────────────────────► _infer_related() when related_commands is None

appname: str ────────────────────────────────────────► appname, synopsis prefix

All of the above ────────────────────────────────────► context dict
                                                            │
                                                       jinja2.Template.render(**context)
                                                            │
                                                       str (rendered content)
                                                            │
                                                    IO[str].write() or Path.write_text()
```

### gen_docs_tree() Orchestration Flow

```
gen_docs_tree(appname, command_groups, output_dir, templates, file_prepender)
    │
    ├── templates.validate()  — raises ValueError if any template string is empty
    │
    ├── output_dir.mkdir(parents=True, exist_ok=True)
    │
    ├── for each CommandGroup in command_groups:
    │     for each cmd_class in group.commands:
    │       if not cmd_class.hidden:
    │         filename = f"{appname}-{cmd_class.name}.{ext}"   ← ext from template file naming
    │         with open(output_dir / filename, "w") as f:
    │           if file_prepender:
    │               f.write(file_prepender(filename))
    │           gen_docs(cmd_class, f, templates.command_template, appname, command_groups)
    │         generated_files.append(filename)
    │
    └── render index template with context {"files": generated_files}
          └── write to output_dir / templates.index_file_name
```

### Key Data Flows

1. **Flag extraction:** `type[BaseCommand]` → `fill_parser()` → `argparse._actions` → `list[FlagInfo]`. This is a read-only introspection; the parser is discarded immediately.
2. **Related command inference:** When `cmd_class.related_commands is None`, `_infer_related()` walks `command_groups` to find which group `cmd_class` belongs to, then returns the names of all non-hidden siblings excluding the command itself.
3. **Template rendering:** The assembled context dict is passed to Jinja2's `Template.render()` which returns a string. `gen_docs()` writes this string to the supplied writer. `gen_docs_tree()` opens files on disk and passes them as writers.
4. **Index generation:** After all per-command files are written, `gen_docs_tree()` collects the generated filenames into a list and renders the index template with `{"files": [...]}`.

## How BaseCommand Changes Interact with Existing Validation

The two new attributes are **class-level attributes with defaults**, not instance attributes set in `__init__`:

```python
class BaseCommand:
    # Existing mandatory attributes (no defaults — validated in __init__)
    name: str
    help_msg: str
    overview: str
    # Existing optional class attributes (already have defaults)
    common: bool = False
    hidden: bool = False
    # NEW optional class attributes
    examples: list[tuple[str, str]] = []  # list of (description, command_line)
    related_commands: list[str] | None = None  # None = auto-infer from group
```

`BaseCommand.__init__()` validates only `("name", "help_msg", "overview")` via `getattr(self, attr_name, None) is None`. The new attributes are never in the mandatory list, so **no changes to `__init__` validation are needed**. Existing subclasses that do not declare `examples` or `related_commands` silently inherit the class defaults.

The `common and hidden` check in `__init__` is also unaffected — it is independent of the new attributes.

**Mutable default warning:** `examples: list[tuple[str, str]] = []` on a class body is a shared mutable default. Subclasses that declare `examples = [...]` at class level are fine because they shadow the parent's class attribute. The risk (accidental mutation of the base class list) is low in practice because gendocs only reads the list. If desired, `[]` can be replaced with `dataclasses.field(default_factory=list)` — but since `BaseCommand` is not a dataclass, the conventional Python approach is to document that subclasses must override the attribute, not mutate it.

## Suggested Build Order

Dependencies between components determine the order phases should implement them:

```
1. Data structures (no dependencies)
   └── FlagInfo, ExampleInfo, TemplateInfo (dataclasses + TemplateInfo.validate())

2. BaseCommand new attributes (depends on: understanding of step 1 types)
   └── Add `examples` and `related_commands` class-level defaults to BaseCommand in dispatcher.py
   └── Update BaseCommand docstring

3. Argparse extraction helper (depends on: FlagInfo, BaseCommand.fill_parser contract)
   └── _extract_flags(cmd_class) → list[FlagInfo]

4. Related-command inference helper (depends on: CommandGroup, BaseCommand.related_commands)
   └── _infer_related(cmd_class, command_groups) → list[str]

5. Template context builder (depends on: steps 1-4)
   └── _build_template_context(cmd_class, appname, command_groups) → dict[str, Any]

6. Jinja2 environment factory (depends on: no external; internal filter definitions)
   └── _make_jinja_env() → jinja2.Environment  (with indent, repeat filters)

7. gen_docs() (depends on: steps 5-6)
   └── gen_docs(cmd_class, writer, template_str, appname, command_groups) → None

8. gen_docs_tree() (depends on: step 7, TemplateInfo)
   └── gen_docs_tree(appname, command_groups, output_dir, templates, file_prepender) → None

9. __init__.py exports (depends on: all above are implemented and tested)
   └── Add imports + extend __all__

10. Tests (should be written alongside each step, not last)
    └── test_gendocs.py covering all public functions, dataclasses, filters, edge cases
```

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| Small CLI (< 20 commands) | Current design is entirely sufficient; no batching needed |
| Medium CLI (20-200 commands) | Still fine; argparse introspection per command is fast, no caching needed |
| Large CLI (200+ commands) | Could cache `_extract_flags()` results keyed by command class if generation time becomes noticeable; unlikely to matter in practice |

### Scaling Priorities

1. **First concern — correctness:** Template rendering with `StrictUndefined` catches missing context keys immediately. Validate `TemplateInfo` before writing any files.
2. **Second concern — hidden command filtering:** `gen_docs_tree()` must skip `cmd_class.hidden == True` to avoid generating docs for hidden/deprecated commands. This is already handled by checking the class attribute before file creation.

## Anti-Patterns

### Anti-Pattern 1: Using `_CustomArgumentParser` for Flag Extraction

**What people do:** Pass a `_CustomArgumentParser` instance (which requires a `HelpBuilder`) to `fill_parser()` in order to reuse the existing infrastructure.

**Why it's wrong:** `_CustomArgumentParser` is a private class (`_` prefix, not exported) requiring a `HelpBuilder` constructed with the full app context. Using it couples `gendocs` to the help system unnecessarily. The completion module already demonstrates the correct approach: use a plain `argparse.ArgumentParser()`.

**Do this instead:** Instantiate `argparse.ArgumentParser()` directly and call `fill_parser(parser)` with a `# type: ignore[arg-type]` annotation (as completion.py line 223 does), since the formal parameter type is `_CustomArgumentParser` but the method only uses standard `argparse.ArgumentParser` methods.

### Anti-Pattern 2: Generating Docs from a Live Dispatcher Instance

**What people do:** Accept a `Dispatcher` instance as input to `gen_docs_tree()` and extract commands from `dispatcher.commands`.

**Why it's wrong:** `dispatcher.commands` is a flat `dict[str, type[BaseCommand]]` that loses group membership information — `CommandGroup.name` is gone, and the association between a command and its siblings (needed for `related_commands` inference) is gone. The caller would need to pass the original `command_groups` list anyway.

**Do this instead:** Accept `command_groups: list[CommandGroup]` directly, which is the same input the `Dispatcher` was constructed with and retains full group structure.

### Anti-Pattern 3: Parsing `BaseCommand.overview` to Extract Examples

**What people do:** Treat `overview` as a free-form string and apply heuristics (like gencodo's `ExampleParser`) to extract examples from it.

**Why it's wrong:** gencodo needs `ExampleParser` because Cobra's `Example` field is a raw multi-line string with no structure. craft-cli already stores `overview` as a multi-line string too, but the project decision is to add a **structured** `examples` attribute. Parsing `overview` would be fragile and redundant.

**Do this instead:** Read `BaseCommand.examples` (a `list[tuple[str, str]]`) directly. Commands that want examples in their docs declare them explicitly.

### Anti-Pattern 4: Bundling Default Templates in gendocs.py

**What people do:** Embed default Markdown or reST templates as module-level string constants so callers can use them without supplying their own.

**Why it's wrong:** Default templates encode opinions about documentation structure and format that will diverge from what different consumers (snapcraft, charmcraft, rockcraft, etc.) actually need. Each consumer must supply templates matching its own documentation system.

**Do this instead:** Require the caller to supply `TemplateInfo` with all three fields populated; validate with `TemplateInfo.validate()` and raise `ValueError` if any are empty. Reference examples (like gencodo's `examples/command.md`) can be shipped as documentation, not as runtime defaults.

## Integration Points

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| `gendocs` → `dispatcher.BaseCommand` | Direct class attribute access (`.name`, `.help_msg`, `.overview`, `.hidden`, `.examples`, `.related_commands`) + calling `.fill_parser()` | Read-only; no writes to BaseCommand state |
| `gendocs` → `dispatcher.CommandGroup` | Direct `NamedTuple` field access (`.name`, `.commands`) | Read-only iteration |
| `gendocs` → `argparse` (stdlib) | Instantiates `ArgumentParser()`, calls `fill_parser()`, walks `._actions` | The `._actions` access is a private attribute; already used by both `dispatcher.py` and `completion.py` |
| `gendocs` → `jinja2` | `jinja2.Environment`, `Template.render()` | Jinja2 already in the dependency graph via `completion/` |
| `gendocs` → `craft_cli.__init__` | Symbols exported via `from .gendocs import ...` | One-way: `__init__` imports from `gendocs`; `gendocs` does NOT import from `craft_cli.__init__` (avoids circular imports) |
| `gendocs` → `pathlib.Path` | `gen_docs_tree()` uses `Path` for output directory and file creation | Standard library only |

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| Caller's documentation build system | Calls `gen_docs_tree()` from a build script (e.g., a `docs/` Makefile or Sphinx extension) | No runtime coupling; purely a build-time invocation |
| Jinja2 | Direct Python import; no network, no filesystem loader | Templates are passed as strings, not loaded from files |

## Sources

- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/dispatcher.py` — `BaseCommand`, `CommandGroup`, `_CustomArgumentParser`, `Dispatcher.load_command()`
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/completion/completion.py` — argparse extraction precedent (lines 219-228), Jinja2 Environment setup (lines 208-216)
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/__init__.py` — current `__all__` pattern for extending public API
- `/home/artem.konev@canonical.com/Documents/gencodo/gencodo.go` — reference implementation: `GenDocs()`, `genDocsTree()`, `TemplateInfo`, `FlagInfo`, `ExampleInfo`, `funcMap` (indent/repeat filters), `executeTemplate()`
- `/home/artem.konev@canonical.com/Documents/gencodo/examples/command.md` — Markdown template example showing template variable usage
- `/home/artem.konev@canonical.com/Documents/gencodo/examples/command.rst` — reST template example showing `repeat "-" .HeadingLen` pattern
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/.planning/PROJECT.md` — project requirements and key decisions
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/.planning/codebase/ARCHITECTURE.md` — existing layer structure
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/.planning/codebase/CONVENTIONS.md` — naming, export, and module design conventions

---
*Architecture research for: gendocs module integration into craft-cli*
*Researched: 2026-02-23*
