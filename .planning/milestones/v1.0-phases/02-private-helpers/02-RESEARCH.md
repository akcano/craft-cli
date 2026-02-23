# Phase 2: Private Helpers - Research

**Researched:** 2026-02-23
**Domain:** argparse internals, Jinja2 Environment configuration, craft-cli BaseCommand/CommandGroup
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Flag extraction (_extract_flags)**
- Only extract optional flags (--flag style); skip positional arguments entirely
- Flatten mutually exclusive groups into individual flags (no group metadata)
- Skip flags with help=argparse.SUPPRESS (per requirement) and _HelpAction

**Related command inference (_infer_related)**
- "Siblings" means commands in the exact same immediate CommandGroup only; do not traverse parent or child groups
- When no visible (non-hidden) siblings exist, return an empty list (do not look up a level)
- Sort inferred related commands alphabetically by name
- Validate explicitly-set related_commands: if a named command does not exist in the provided command_groups, raise ValueError

**Template context contracts (_build_template_context)**
- Derive `synopsis` from argparse's `format_usage()` output
- When a command has no long description, set `long` to empty string (template handles with `{% if long %}`)
- Validate that `command_name` and `short` are non-empty; raise ValueError if either is missing

**Error philosophy**
- Strict at validation boundaries: raise ValueError for invalid related command references and empty required context keys
- Let Jinja2 StrictUndefined errors propagate raw (no wrapping in custom exceptions)
- Standard Python error propagation — no silent failures

### Claude's Discretion
- Default value formatting when argparse default is None or not set
- Whether to skip flags with default=argparse.SUPPRESS (vs only help=SUPPRESS)
- How to compute `ref` (command reference anchor) — consult gencodo reference
- Where to place examples tuple-to-ExampleInfo conversion (inline in _build_template_context or separate helper)
- How to handle fill_parser() errors in _extract_flags (propagate vs return empty)
- `heading_len` computation logic
- `repeat` filter implementation details

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| HELP-01 | `_extract_flags(command_class)` instantiates `argparse.ArgumentParser()`, calls `fill_parser()`, iterates `parser._actions`, skips `_HelpAction` and `argparse.SUPPRESS` help, returns `list[FlagInfo]` | argparse internals verified: `parser._actions` iteration, `isinstance(action, argparse._HelpAction)` check, `action.help == argparse.SUPPRESS` check, `action.option_strings` for positional exclusion |
| HELP-02 | `_infer_related(command, command_groups)` returns `related_commands` if set, otherwise names of other non-hidden commands in the same `CommandGroup` | CommandGroup is a NamedTuple with `commands: Sequence[type[BaseCommand]]`; iteration pattern verified; ValueError path for invalid explicit names verified |
| HELP-03 | `_build_template_context(command, appname, command_groups)` returns a `dict` with all template variables: `ref`, `command_name`, `short`, `long`, `synopsis`, `examples`, `flags`, `related_commands`, `heading_len`, `appname` | All 10 keys identified; `format_usage()` produces `"usage: prog [options]\n"` — strip `"usage: "` prefix and trailing whitespace; ExampleInfo conversion from `list[tuple[str, str]]` is inline |
| HELP-04 | `_make_jinja_env()` creates a Jinja2 `Environment` with `autoescape=False`, `undefined=StrictUndefined`, `trim_blocks=True`, `lstrip_blocks=True`, `keep_trailing_newline=True`, and custom filters: `indent` (indents ALL lines including first), `repeat` | Jinja2 3.1.2 installed; `StrictUndefined` raises `UndefinedError`; built-in `do_indent(s, width, first=True)` provides all-line indentation; `repeat` is a trivial `s * n` implementation; `S701` noqa required |

</phase_requirements>

## Summary

Phase 2 implements four private helpers in `craft_cli/gendocs.py` that serve as the internal machinery for Phase 3's public API. All four functions operate on standard library types (`argparse`) and project-internal types (`BaseCommand`, `CommandGroup`, `FlagInfo`, `ExampleInfo`) that are already in the codebase. No new dependencies are needed.

The core technical challenge is argparse internals: `parser._actions` is a private attribute (requiring `# noqa: SLF001`), and the iteration logic must correctly distinguish positional actions from optional flags, filter suppressed and help actions, and convert action metadata to `FlagInfo`. This pattern already exists in `craft_cli/dispatcher.py` (line 406) and `craft_cli/completion/completion.py` (line 226), providing verified precedent.

Jinja2 Environment configuration is straightforward: the project already uses `jinja2>=3.1.5` and the completion module shows the established pattern. The custom `indent` filter wraps Jinja2's built-in `do_indent` with `first=True`, making it a one-liner. The `repeat` filter is `s * n`. The `autoescape=False` setting will trigger ruff rule `S701` and requires a `# noqa: S701` comment at the constructor call site.

**Primary recommendation:** Implement all four helpers in `craft_cli/gendocs.py` following the completion.py argparse pattern; use `argparse.ArgumentParser(prog=command.name, add_help=False)` to avoid `_HelpAction` appearing in `_actions`; wrap `jinja2.filters.do_indent` for the `indent` filter.

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `argparse` | stdlib | Parse command flags for extraction | Already used by BaseCommand.fill_parser() everywhere |
| `jinja2` | >=3.1.5 (3.1.2 installed) | Jinja2 Environment creation | Project dependency; completion module already uses it |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `jinja2.undefined.StrictUndefined` | same | Raises on missing template vars | Required by HELP-04 spec |
| `jinja2.filters.do_indent` | same | All-line indent implementation | `first=True` makes it indent every line including first |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `do_indent(s, first=True)` | Custom indent implementation | `do_indent` is tested Jinja2 code; custom is unnecessary |
| `isinstance(action, argparse._HelpAction)` | `add_help=False` on parser | `add_help=False` is cleaner (no _HelpAction generated at all); either works |

**Installation:** No new dependencies. `jinja2` is already in `pyproject.toml` dependencies.

## Architecture Patterns

### Recommended Project Structure

All four helpers go into `craft_cli/gendocs.py` alongside the existing dataclasses. No new files needed for this phase.

```
craft_cli/gendocs.py         # Phase 1 dataclasses + Phase 2 private helpers
tests/unit/test_gendocs.py   # Phase 1 tests + Phase 2 tests (same file)
```

### Pattern 1: argparse Action Iteration (verified from codebase)

**What:** Iterate `parser._actions` with `# noqa: SLF001`, skip by type and help value
**When to use:** `_extract_flags` implementation
**Example:**
```python
# Matches pattern from craft_cli/completion/completion.py:226 and dispatcher.py:406
import argparse
from craft_cli.gendocs import FlagInfo

def _extract_flags(command_class: type[BaseCommand]) -> list[FlagInfo]:
    parser = argparse.ArgumentParser(prog=command_class.name, add_help=False)
    command_class(None).fill_parser(parser)
    flags: list[FlagInfo] = []
    for action in parser._actions:  # noqa: SLF001
        if not action.option_strings:
            continue  # skip positionals
        if action.help == argparse.SUPPRESS:
            continue  # skip suppressed flags
        name = max(action.option_strings, key=len)
        usage = action.help or ""
        default = str(action.default) if action.default is not None else ""
        flags.append(FlagInfo(name=name, usage=usage, default_value=default))
    return flags
```

Note: `add_help=False` means `_HelpAction` is never added, so no `isinstance` check needed. However, if `add_help=True` is used instead, add `isinstance(action, argparse._HelpAction)` guard.

### Pattern 2: CommandGroup Sibling Traversal (verified)

**What:** Find the group containing the command, collect non-hidden siblings
**When to use:** `_infer_related` when `command_class.related_commands is None`
**Example:**
```python
from craft_cli.dispatcher import CommandGroup

def _infer_related(
    command_class: type[BaseCommand],
    command_groups: list[CommandGroup],
) -> list[str]:
    if command_class.related_commands is not None:
        # Validate all explicit names exist
        all_names = {c.name for g in command_groups for c in g.commands}
        for name in command_class.related_commands:
            if name not in all_names:
                raise ValueError(
                    f"related command {name!r} not found in command_groups"
                )
        return command_class.related_commands
    # Infer from same group
    for group in command_groups:
        if command_class in group.commands:
            siblings = [
                c.name for c in group.commands
                if c is not command_class and not c.hidden
            ]
            return sorted(siblings)
    return []
```

### Pattern 3: Jinja2 Environment with Custom Filters (verified)

**What:** Create Environment with StrictUndefined and register `indent`/`repeat` filters
**When to use:** `_make_jinja_env`
**Example:**
```python
from jinja2 import Environment, StrictUndefined
from jinja2.filters import do_indent

def _make_jinja_env() -> Environment:
    env = Environment(  # noqa: S701
        autoescape=False,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )

    def _indent(s: str, width: int = 4, blank: bool = False) -> str:
        return do_indent(s, width=width, first=True, blank=blank)

    def _repeat(s: str, n: int) -> str:
        return s * n

    env.filters["indent"] = _indent
    env.filters["repeat"] = _repeat
    return env
```

### Pattern 4: Template Context Dict (verified)

**What:** Build the 10-key dict consumed by Jinja2 templates
**When to use:** `_build_template_context`
**Example:**
```python
import re

def _build_template_context(
    command_class: type[BaseCommand],
    appname: str,
    command_groups: list[CommandGroup],
) -> dict[str, object]:
    command_name = command_class.name
    short = command_class.help_msg
    if not command_name:
        raise ValueError("command_name must not be empty")
    if not short:
        raise ValueError("short (help_msg) must not be empty")

    long = (command_class.overview or "").strip()

    # synopsis from argparse format_usage()
    parser = argparse.ArgumentParser(prog=f"{appname} {command_name}", add_help=False)
    command_class(None).fill_parser(parser)
    raw_usage = parser.format_usage()
    synopsis = re.sub(r"^usage:\s*", "", raw_usage).strip()

    # Convert examples tuples to ExampleInfo
    examples = [ExampleInfo(info=info, usage=usage) for info, usage in command_class.examples]

    flags = _extract_flags(command_class)
    related_commands = _infer_related(command_class, command_groups)
    heading_len = len(command_name)
    ref = command_name.replace("-", "_").replace(" ", "_")

    return {
        "ref": ref,
        "command_name": command_name,
        "short": short,
        "long": long,
        "synopsis": synopsis,
        "examples": examples,
        "flags": flags,
        "related_commands": related_commands,
        "heading_len": heading_len,
        "appname": appname,
    }
```

### Anti-Patterns to Avoid

- **Creating `_CustomArgumentParser` for extraction:** `_CustomArgumentParser` requires a `HelpBuilder` and is for runtime dispatch only. Use plain `argparse.ArgumentParser` for metadata extraction (as completion.py does).
- **Wrapping StrictUndefined errors in custom exceptions:** Requirement says "let Jinja2 StrictUndefined errors propagate raw."
- **Using `parser._mutually_exclusive_groups` to flatten groups:** Not needed — individual actions from mutually exclusive groups already appear flat in `parser._actions`.
- **Global filter mutation:** Do not mutate `jinja2.defaults.DEFAULT_FILTERS`; register only on the returned `env.filters` dict.
- **Silent fill_parser() failures:** Propagate exceptions from `fill_parser()` — no try/except wrapping.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| All-line indentation | Custom line-splitting loop | `jinja2.filters.do_indent(s, first=True)` | Already handles edge cases (empty strings, trailing newlines) |
| Argparse action detection | String matching on action class names | `isinstance(action, argparse._HelpAction)` or `add_help=False` | Type-safe and stable across Python versions |

**Key insight:** argparse action inspection via `parser._actions` is already established in this codebase. Follow the existing `# noqa: SLF001` pattern rather than working around it.

## Common Pitfalls

### Pitfall 1: add_help=True leaks _HelpAction into extracted flags
**What goes wrong:** If `argparse.ArgumentParser()` is created with default `add_help=True`, `_HelpAction` appears as the first element of `parser._actions`. Without filtering, it would produce a spurious `FlagInfo(name="--help", ...)`.
**Why it happens:** `add_help=True` is the default to make parsers user-friendly.
**How to avoid:** Use `add_help=False` when constructing the parser for extraction. This is cleaner than filtering post-hoc with `isinstance`. The requirement says to skip `_HelpAction` — both approaches satisfy it.
**Warning signs:** Tests see a `FlagInfo` with `name="--help"` in the result list.

### Pitfall 2: S701 ruff lint failure on autoescape=False
**What goes wrong:** `ruff check` fails with `S701` ("Jinja2 templates with `autoescape=False`") on the `Environment()` constructor.
**Why it happens:** The project's ruff config enables `"S701"`. `autoescape=False` is the correct setting for doc generation (not HTML), but ruff flags it regardless.
**How to avoid:** Add `# noqa: S701` on the `Environment(` line.
**Warning signs:** `ruff check craft_cli/gendocs.py` fails after adding `_make_jinja_env`.

### Pitfall 3: SLF001 ruff lint failure on parser._actions
**What goes wrong:** `ruff check` fails with `SLF001` ("Private member accessed") on `parser._actions`.
**Why it happens:** `_actions` is a name-mangled private attribute of `ArgumentParser`.
**How to avoid:** Add `# noqa: SLF001` on the `parser._actions` access line. This is the established pattern in `dispatcher.py:406` and `completion.py:226`.
**Warning signs:** `ruff check craft_cli/gendocs.py` fails after adding `_extract_flags`.

### Pitfall 4: format_usage() "usage: " prefix left in synopsis
**What goes wrong:** `synopsis` context key contains `"usage: myapp build [options]"` with the `"usage: "` prefix, which looks wrong in rendered templates.
**Why it happens:** `argparse.ArgumentParser.format_usage()` always prepends `"usage: "` to its output.
**How to avoid:** Strip with `re.sub(r"^usage:\s*", "", raw_usage).strip()` or `raw_usage.removeprefix("usage: ").strip()`.
**Warning signs:** Template output shows `"usage: myapp build"` instead of `"myapp build"`.

### Pitfall 5: default_value formatting edge cases
**What goes wrong:** `str(None)` produces `"None"` which is confusing in docs; `False` from `store_true` produces `"False"`.
**Why it happens:** `action.default` can be `None` (no default set), `False` (boolean flags), or `argparse.SUPPRESS`.
**How to avoid:** Use `str(action.default) if action.default is not None else ""`. For `False`, `str(False)` = `"False"` which is acceptable. If `action.default is argparse.SUPPRESS`, treat as empty string (same as None case since `argparse.SUPPRESS == "==SUPPRESS=="` which is truthy — check with `action.default is argparse.SUPPRESS` not `== None`).
**Warning signs:** FlagInfo.default_value contains literal `"None"` strings.

### Pitfall 6: _infer_related command identity check
**What goes wrong:** Using `c.name != command_class.name` instead of `c is not command_class` to exclude self from siblings.
**Why it happens:** Name-based comparison seems natural but fails if two classes happen to share the same name (caught earlier by Dispatcher, but defensively wrong).
**How to avoid:** Use `c is not command_class` (identity check) as demonstrated in the verified pattern above.
**Warning signs:** A command appears in its own `related_commands` list.

### Pitfall 7: Jinja2 default indent filter overwrite semantics
**What goes wrong:** Assigning to `env.filters["indent"]` overwrites Jinja2's built-in `indent` filter. This is intentional but must match the spec: `first=True` always, not as an opt-in parameter.
**Why it happens:** The spec says "indent indents every line including the first" — the built-in defaults to `first=False`.
**How to avoid:** The custom filter must always pass `first=True` to `do_indent`. If a `width` parameter is exposed, keep `first` hardcoded to `True`.
**Warning signs:** Template `{{ text | indent(4) }}` does not indent the first line of multi-line text.

## Code Examples

Verified patterns from official sources and codebase inspection:

### Jinja2 Environment with StrictUndefined
```python
# Source: jinja2 docs + verified against Jinja2 3.1.2
from jinja2 import Environment, StrictUndefined

env = Environment(  # noqa: S701
    autoescape=False,
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True,
    keep_trailing_newline=True,
)
# StrictUndefined raises UndefinedError on missing variable access:
# jinja2.exceptions.UndefinedError: 'foo' is undefined
```

### Custom filter registration
```python
# Source: https://jinja.palletsprojects.com/en/stable/api (Context7 verified)
from jinja2.filters import do_indent

env.filters["indent"] = lambda s, width=4, blank=False: do_indent(s, width=width, first=True, blank=blank)
env.filters["repeat"] = lambda s, n: s * n
```

### argparse action iteration (canonical codebase pattern)
```python
# Source: craft_cli/completion/completion.py:222-226 + dispatcher.py:406
import argparse

parser = argparse.ArgumentParser(prog=command_class.name, add_help=False)
command_class(None).fill_parser(parser)
for action in parser._actions:  # noqa: SLF001
    if not action.option_strings:
        continue  # positional — skip
    if action.help == argparse.SUPPRESS:
        continue  # suppressed — skip
    # action is an extractable optional flag
```

### format_usage() stripping
```python
# Source: verified with Python 3.10 argparse
import re

parser = argparse.ArgumentParser(prog=f"{appname} {command_name}", add_help=False)
command_class(None).fill_parser(parser)
raw = parser.format_usage()  # e.g. "usage: myapp build [-h] [--verbose] target\n"
synopsis = re.sub(r"^usage:\s*", "", raw).strip()  # "myapp build [-h] [--verbose] target"
```

### ExampleInfo conversion inline in _build_template_context
```python
# Source: CONTEXT.md Specific Ideas + Phase 1 dataclass definition
from craft_cli.gendocs import ExampleInfo

examples = [
    ExampleInfo(info=info, usage=usage)
    for info, usage in command_class.examples  # list[tuple[str, str]]
]
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Jinja2 `indent` with `first=False` (default) | Override `indent` with `first=True` always | Phase 2 decision | All-line indentation for RST/markdown block formatting |
| No doc generation | New `_extract_flags`, `_infer_related`, `_build_template_context`, `_make_jinja_env` | Phase 2 | Enables Phase 3 public API |

**Deprecated/outdated:**
- `jinja2.Undefined` (base class): use `StrictUndefined` instead for doc generation — missing vars should be loud errors.

## Open Questions

1. **`ref` computation for commands with spaces in their name**
   - What we know: `command_class.name` is typically a single word or hyphenated string (e.g., `"build"`, `"gen-docs"`). The `ref` is used as a template anchor.
   - What's unclear: Whether spaces are possible in `BaseCommand.name`. `Dispatcher.__init__` does not document this constraint.
   - Recommendation: Replace hyphens and spaces with underscores (`command_name.replace("-", "_").replace(" ", "_")`). This is safe for both RST and Markdown anchor IDs.

2. **`default=argparse.SUPPRESS` on flags (not help)**
   - What we know: CONTEXT.md marks this as Claude's discretion. `argparse.SUPPRESS` as a `default` value means the attribute is omitted from the namespace if not provided.
   - What's unclear: Should such flags show an empty `default_value` or be excluded entirely?
   - Recommendation: Treat `action.default is argparse.SUPPRESS` the same as `action.default is None` — produce `default_value=""`. The flag itself is still visible (its `help` is not SUPPRESS), so it should appear in docs.

3. **`fill_parser()` error propagation**
   - What we know: CONTEXT.md marks this as Claude's discretion. The completion.py pattern does not wrap `fill_parser()` in try/except.
   - What's unclear: Whether any real-world commands raise in `fill_parser()` under `config=None`.
   - Recommendation: Propagate — consistent with the codebase's error philosophy and completion.py precedent. Document that `_extract_flags(command_class)` may raise if `fill_parser()` raises.

## Sources

### Primary (HIGH confidence)
- `/websites/jinja_palletsprojects_en_stable` — Environment parameters, StrictUndefined, indent filter signature, filter registration pattern
- `craft_cli/dispatcher.py:406` — `parser._actions` iteration with `# noqa: SLF001` (project precedent)
- `craft_cli/completion/completion.py:222-226` — `argparse.ArgumentParser()` + `fill_parser()` + `parser._actions` pattern
- Python 3.10 `argparse` stdlib — `_HelpAction`, `SUPPRESS`, `format_usage()`, `_actions` — verified by direct execution

### Secondary (MEDIUM confidence)
- `pyproject.toml` ruff config — S701 and SLF001 rules confirmed active; noqa pattern required

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — argparse is stdlib, Jinja2 is a project dependency; no new installs
- Architecture: HIGH — all patterns verified against running code and direct execution
- Pitfalls: HIGH — S701/SLF001 confirmed from pyproject.toml; argparse edge cases verified by execution

**Research date:** 2026-02-23
**Valid until:** 2026-03-23 (stable stdlib + Jinja2; no fast-moving dependencies)
