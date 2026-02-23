# Phase 3: Public API and Exports - Research

**Researched:** 2026-02-23
**Domain:** Python public API design, Jinja2 rendering, pathlib file I/O, package exports
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **Output file naming**: Per-command filenames use hyphenated form: `command-name`. Spaces replaced with hyphens: `remote add` -> `remote-add`. File extension controlled by `file_extension` parameter on `gen_docs_tree()`, default `.md`.
- **Index template context**: Index template receives `files` (list of dicts) and `appname` (str). Each entry in `files` is a dict with: `filename`, `command_name`, `short`, `group_name`. Return value of `gen_docs_tree()` remains `list[str]` of plain filenames per spec.
- **Error behavior**: Let Jinja2 exceptions propagate naturally. No upfront template validation. No input validation on appname/command_groups. On partial failure, leave partial output in place.
- **gen_docs() contract**: Returns `None`. Accepts template as a string (not pre-compiled Template object). Does not flush the writer. `gen_docs_tree()` compiles template once internally and reuses across commands; `gen_docs()` public API still takes a string and compiles per call.

### Claude's Discretion

- Internal helper structure (e.g., whether gen_docs_tree uses a private _render helper or calls gen_docs directly)
- Encoding handling details
- Exact parameter ordering in function signatures (follow existing craft-cli conventions)

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| API-01 | `gen_docs(command, writer, template, appname, command_groups)` renders a single command to any IO writer using the provided Jinja2 template string | Jinja2 `Environment.from_string()` + `template.stream()` pattern; `TextIO` type annotation; `_make_jinja_env()` already available |
| API-02 | `gen_docs_tree(appname, command_groups, output_dir, templates, file_prepender=None)` iterates all non-hidden commands, writes files to `output_dir`, generates index file | `pathlib.Path.mkdir(parents=True, exist_ok=True)` required (ruff PTH); filename hyphenation logic; index context dict shape locked in CONTEXT.md |
| API-03 | Hidden commands (`.hidden = True`) are excluded from `gen_docs_tree()` output | `BaseCommand.hidden: bool = False` exists in dispatcher.py; filter by `not command_class.hidden` |
| API-04 | `output_dir` created if it does not exist | Must use `pathlib.Path(output_dir).mkdir(parents=True, exist_ok=True)` — ruff PTH rules forbid `os.makedirs`; REQUIREMENTS.md says `os.makedirs` but linter wins |
| API-05 | `gen_docs_tree()` returns `list[str]` of generated filenames | Plain filename strings; rich dicts only in index template context |
| EXP-01 | `FlagInfo`, `ExampleInfo`, `TemplateInfo`, `gen_docs`, `gen_docs_tree` added to `craft_cli/__init__.py` `__all__` | Current `__all__` is alphabetically ordered; existing imports pattern in `__init__.py` to follow |
| TEST-01 | Unit tests in `tests/unit/test_gendocs.py` covering all behaviors | File already exists with 48 passing tests; new tests append to it; use `tmp_path` pytest fixture for file I/O tests; `io.StringIO` for writer |
</phase_requirements>

## Summary

Phase 3 implements two public functions (`gen_docs` and `gen_docs_tree`) on top of the private helpers already built in Phase 2, then exports five public symbols from `craft_cli/__init__.py`. All infrastructure is in place: `gendocs.py` exists with dataclasses and helpers, `_make_jinja_env()` returns a fully-configured environment, `_build_template_context()` produces the per-command dict, and `test_gendocs.py` already has 48 passing tests.

The most significant implementation constraint is the ruff linter. The requirements doc says `os.makedirs(exist_ok=True)` for API-04, but the project enforces ruff PTH rules, which forbid `os.makedirs` and require `pathlib.Path.mkdir(parents=True, exist_ok=True)`. The same PTH rules require that the `output_dir` parameter be typed as `pathlib.Path` or accept `str | Path` and convert internally. The IO writer convention in the project is `TextIO` (from `typing`), not `IO[str]` from `collections.abc`.

The internal design choice (Claude's discretion) of whether `gen_docs_tree` calls `gen_docs()` directly or uses a private `_render` helper matters for the template compilation optimization in CONTEXT.md: `gen_docs_tree()` compiles once and reuses, but `gen_docs()` public API compiles per call. This means `gen_docs_tree` must NOT call `gen_docs()` directly if it needs to reuse the compiled template. A private `_render_command(command_class, writer, compiled_template, appname, command_groups)` helper is the natural solution.

The export step is mechanical: add the five symbols to `craft_cli/__init__.py` following the alphabetical `__all__` convention and the existing import-from-submodule pattern.

**Primary recommendation:** Use `pathlib.Path` throughout, compile template once in `gen_docs_tree`, write test coverage with `tmp_path` fixture and `io.StringIO` writers.

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| jinja2 | >=3.1.5 (project dep) | Template rendering | Already project dependency; `_make_jinja_env()` configured |
| pathlib | stdlib | Directory creation, file writing | Ruff PTH rules mandate pathlib over `os.path`/`os.makedirs` |
| io | stdlib | `StringIO` for in-memory writer in tests | Standard test pattern for IO writers |
| typing | stdlib | `TextIO` type annotation | Project convention: `TextIO` from `typing` used in printer.py and messages.py |
| collections.abc | stdlib | `Callable` type annotation | Project convention: `Callable` from `collections.abc` (not `typing`) |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest `tmp_path` | built-in fixture | Temporary directory for file output tests | All `gen_docs_tree` file I/O tests |
| jinja2.exceptions | stdlib | `UndefinedError`, `TemplateSyntaxError` | Tests verifying error propagation |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `pathlib.Path.mkdir()` | `os.makedirs()` | os.makedirs is flagged by ruff PTH103; pathlib is required |
| `TextIO` (typing) | `IO[str]` (collections.abc) | Project uses `TextIO` in existing IO-accepting functions |
| Calling `gen_docs()` in loop | Private `_render_command()` helper | Must compile once; direct call would compile per invocation |

## Architecture Patterns

### Recommended Project Structure

The module is a single file (`craft_cli/gendocs.py`), no structural changes needed. Additions:

```
craft_cli/
├── gendocs.py           # Add gen_docs(), gen_docs_tree() after existing helpers
└── __init__.py          # Add 5 symbols to imports + __all__
tests/unit/
└── test_gendocs.py      # Append gen_docs and gen_docs_tree test classes
```

### Pattern 1: gen_docs — Single Command Rendering

**What:** Compiles Jinja2 template string, renders with `_build_template_context`, writes to writer.
**When to use:** Public API for single command; also used conceptually in gen_docs_tree.

```python
def gen_docs(
    command: type[BaseCommand],
    writer: TextIO,
    template: str,
    appname: str,
    command_groups: list[CommandGroup],
) -> None:
    """Render a single command to a writer using the provided Jinja2 template string."""
    env = _make_jinja_env()
    compiled = env.from_string(template)
    context = _build_template_context(command, appname, command_groups)
    writer.write(compiled.render(context))
```

Note: `gen_docs()` compiles per call (per CONTEXT.md decision). Does NOT flush (per CONTEXT.md decision).

### Pattern 2: gen_docs_tree — Tree Output with Template Reuse

**What:** Iterates all non-hidden commands, writes one file each, plus index. Compiles template once.
**When to use:** Full documentation tree generation.

```python
def gen_docs_tree(
    appname: str,
    command_groups: list[CommandGroup],
    output_dir: pathlib.Path,
    templates: TemplateInfo,
    file_prepender: Callable[[str], str] | None = None,
    file_extension: str = ".md",
) -> list[str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    env = _make_jinja_env()
    compiled_cmd = env.from_string(templates.command_template)
    compiled_idx = env.from_string(templates.index_template)

    generated: list[str] = []
    files_context: list[dict[str, str]] = []

    for group in command_groups:
        for cmd in group.commands:
            if cmd.hidden:
                continue
            filename = cmd.name.replace(" ", "-") + file_extension
            context = _build_template_context(cmd, appname, command_groups)
            content = compiled_cmd.render(context)
            if file_prepender is not None:
                content = file_prepender(filename) + content
            (output_dir / filename).write_text(content, encoding="utf-8")
            generated.append(filename)
            files_context.append({
                "filename": filename,
                "command_name": cmd.name,
                "short": cmd.help_msg,
                "group_name": group.name,
            })

    # Write index
    idx_content = compiled_idx.render(files=files_context, appname=appname)
    if file_prepender is not None:
        idx_content = file_prepender(templates.index_file_name) + idx_content
    (output_dir / templates.index_file_name).write_text(idx_content, encoding="utf-8")

    return generated
```

### Pattern 3: Export from __init__.py

**What:** Add import and `__all__` entries following existing alphabetical convention.

```python
# In craft_cli/__init__.py, after existing imports:
from .gendocs import ExampleInfo, FlagInfo, TemplateInfo, gen_docs, gen_docs_tree

# In __all__ (alphabetically merged):
__all__ = [
    "ArgumentParsingError",
    "BaseCommand",
    "CommandGroup",
    "CraftCommandError",
    "CraftError",
    "Dispatcher",
    "EmitterMode",
    "ExampleInfo",      # new
    "FlagInfo",         # new
    "gen_docs",         # new
    "gen_docs_tree",    # new
    "GlobalArgument",
    "HIDDEN",
    "ProvideHelpException",
    "TemplateInfo",     # new
    "emit",
]
```

Note: lowercase `gen_docs` and `gen_docs_tree` sort before uppercase `GlobalArgument` in Python's default sort (uppercase < lowercase in ASCII), so they go after the `G` uppercase entries and before `H`. Wait — standard Python sort: uppercase letters come before lowercase in ASCII. `G` < `g` in ASCII. So `gen_docs` sorts after all uppercase `G*` entries. The correct alphabetical position: `GlobalArgument` (G-l) then `HIDDEN` (H) then `ProvideHelpException` (P)... Actually for Python `__all__`, the project uses case-sensitive sort. Verify ordering: `ExampleInfo` (E), `FlagInfo` (F), `gen_docs` (g), `gen_docs_tree` (g), `GlobalArgument` (G). In ASCII, uppercase G (0x47) < lowercase g (0x67), so `GlobalArgument` sorts before `gen_docs`. The five new symbols in correct ASCII order:
- `ExampleInfo` between `EmitterMode` and `FlagInfo` (E)
- `FlagInfo` between `ExampleInfo` and `GlobalArgument` (F)
- `gen_docs` after `GlobalArgument` — but wait, `HIDDEN` (H=0x48) < `P` < `T` < `e` < `g`. So `gen_docs` and `gen_docs_tree` sort after `emit` (e=0x65, g=0x67). Double-check current `__all__` order: `ArgumentParsingError`, `BaseCommand`, `CommandGroup`, `CraftCommandError`, `CraftError`, `Dispatcher`, `EmitterMode`, `GlobalArgument`, `HIDDEN`, `ProvideHelpException`, `emit`. The `emit` (lowercase e) is currently last. In ASCII: uppercase A-Z (0x41-0x5A) then lowercase a-z (0x61-0x7A). So `emit` (0x65) sorts after all uppercase entries. `gen_docs` (0x67) sorts after `emit` (0x65). Final __all__ order: all uppercase entries first, then `emit`, then `gen_docs`, `gen_docs_tree`.

Confirmed ordering (ASCII sort):
1. `ArgumentParsingError`
2. `BaseCommand`
3. `CommandGroup`
4. `CraftCommandError`
5. `CraftError`
6. `Dispatcher`
7. `EmitterMode`
8. `ExampleInfo`  ← new (E after Em)
9. `FlagInfo`  ← new (F)
10. `GlobalArgument`
11. `HIDDEN`
12. `ProvideHelpException`
13. `TemplateInfo`  ← new (T)
14. `emit`
15. `gen_docs`  ← new (g after e)
16. `gen_docs_tree`  ← new

### Pattern 4: Test Patterns for File Output

**What:** Use `tmp_path` fixture for file output tests, `io.StringIO` for writer tests.

```python
import io
from pathlib import Path

def test_gen_docs_writes_command_name(tmp_path):
    """gen_docs renders command name into output."""
    writer = io.StringIO()
    template = "{{ command_name }}"
    group = CommandGroup(name="grp", commands=[_SomeCommand])
    gen_docs(_SomeCommand, writer, template, "myapp", [group])
    assert _SomeCommand.name in writer.getvalue()

def test_gen_docs_tree_creates_files(tmp_path):
    """gen_docs_tree writes one file per non-hidden command."""
    templates = TemplateInfo(
        index_file_name="index.md",
        index_template="{{ appname }}",
        command_template="{{ command_name }}",
    )
    group = CommandGroup(name="grp", commands=[_CommandA, _HiddenCmd])
    result = gen_docs_tree("myapp", [group], tmp_path, templates)
    assert (tmp_path / "alpha.md").exists()
    assert "hidden-cmd.md" not in [str(p.name) for p in tmp_path.iterdir()]
    assert result == ["alpha.md"]
```

### Anti-Patterns to Avoid

- **Using os.makedirs()**: Ruff PTH103 will flag `os.makedirs`. Use `pathlib.Path.mkdir(parents=True, exist_ok=True)` only.
- **Using os.path.join()**: Ruff PTH118 will flag. Use `/` operator with `pathlib.Path`.
- **Calling gen_docs() inside gen_docs_tree()**: Would re-compile the template on each call, violating the CONTEXT.md decision that gen_docs_tree compiles once. Use a shared compiled template via a private helper or inline.
- **Flushing the writer in gen_docs()**: CONTEXT.md explicitly says caller controls flushing. Do not call `writer.flush()`.
- **Typing Callable with typing.Callable**: Project convention uses `from collections.abc import Callable`, not `from typing import Callable`.
- **IO[str] type annotation**: Use `TextIO` (from `typing`) for writer parameter — matches project conventions in printer.py and messages.py.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Template compilation | Custom string.format loops | `env.from_string(template).render(context)` | Already using Jinja2 with _make_jinja_env |
| Directory creation | Custom path existence checks | `pathlib.Path.mkdir(parents=True, exist_ok=True)` | Built-in, atomic, handles race conditions |
| Filename sanitization | Custom regex | `cmd.name.replace(" ", "-") + file_extension` | Spec is simple: spaces to hyphens only |
| Index file entry building | Complex aggregation class | Simple list of dicts built during command iteration | CONTEXT.md locks the structure |

**Key insight:** All the hard work (Jinja2 env, template context building, flag extraction) is already done in Phase 2. Phase 3 is wiring and I/O.

## Common Pitfalls

### Pitfall 1: os.makedirs vs pathlib.Path.mkdir
**What goes wrong:** REQUIREMENTS.md says `os.makedirs(exist_ok=True)` but ruff PTH103 flags it.
**Why it happens:** The requirement was written without linter awareness.
**How to avoid:** Use `pathlib.Path(output_dir).mkdir(parents=True, exist_ok=True)`. If the parameter type is `str | pathlib.Path`, convert with `pathlib.Path(output_dir)` first.
**Warning signs:** `ruff check` failure with PTH103.

### Pitfall 2: __all__ ordering
**What goes wrong:** New symbols added at end of `__all__` break alphabetical convention.
**Why it happens:** Easy to just append.
**How to avoid:** Note that Python's `sorted()` and ruff's isort use ASCII order: uppercase before lowercase. `gen_docs` (g) sorts after `TemplateInfo` (T) which sorts after `emit` (e). See Architecture Pattern 3 for exact ordering.
**Warning signs:** `ruff check` with I001 (isort) will flag incorrect __all__ order.

### Pitfall 3: Template compilation in gen_docs_tree
**What goes wrong:** Calling the public `gen_docs()` inside `gen_docs_tree()` causes per-command recompilation.
**Why it happens:** Natural to reuse the public function.
**How to avoid:** `gen_docs_tree` should compile both templates once before the loop, then pass the compiled template (or rendered string) to a private helper or inline the render. CONTEXT.md decision: "gen_docs_tree() compiles template once internally and reuses across commands."
**Warning signs:** No functional bug — correctness is preserved — but it's a decision violation.

### Pitfall 4: Index file not added to returned filenames
**What goes wrong:** Including the index filename in the `list[str]` return value.
**Why it happens:** Natural to include all written files.
**How to avoid:** Per REQUIREMENTS.md API-05, the return is "list of generated filenames" for the index template's `.files` context — the index itself is not a command file. The `files_context` list built during the loop feeds the index template, and the return value is that same list of command filenames only.
**Warning signs:** Test for index exclusion from return value.

### Pitfall 5: file_prepender not called for index file
**What goes wrong:** Applying `file_prepender` only to command files, forgetting the index file.
**Why it happens:** Index is written separately after the loop.
**How to avoid:** Apply `file_prepender` to index file as well — the spec says "prepended to each written file's content" (Success Criterion 4). Write the call in both places.
**Warning signs:** Test for file_prepender on index file.

### Pitfall 6: gen_docs_tree output_dir parameter type
**What goes wrong:** Accepting `str` and passing directly to `Path()` operations fails if caller passes `pathlib.Path` and you've typed it as `str`.
**Why it happens:** Requirement text says `output_dir` without specifying type.
**How to avoid:** Type as `pathlib.Path` or use `str | pathlib.Path` and normalize to `Path` at the top of the function. Project style prefers `pathlib.Path` for file system arguments.

### Pitfall 7: gendocs.py __all__ not updated
**What goes wrong:** Adding gen_docs and gen_docs_tree to craft_cli/__init__.py but forgetting to update gendocs.py's own `__all__`.
**Why it happens:** Two `__all__` lists to maintain.
**How to avoid:** Update `gendocs.py __all__` (currently `["ExampleInfo", "FlagInfo", "TemplateInfo"]`) to also include `"gen_docs"` and `"gen_docs_tree"`. Keep alphabetical: `["ExampleInfo", "FlagInfo", "TemplateInfo", "gen_docs", "gen_docs_tree"]`.
**Warning signs:** F401 unused import would not fire, so easy to miss; but ruff RUF100 / ANN rules would catch undocumented exports.

## Code Examples

Verified patterns from codebase and stdlib:

### Pathlib directory creation (API-04)
```python
# PTH-compliant replacement for os.makedirs(output_dir, exist_ok=True)
import pathlib

output_path = pathlib.Path(output_dir)
output_path.mkdir(parents=True, exist_ok=True)
```

### Pathlib file write with encoding
```python
# PTH-compliant file write
(output_path / filename).write_text(content, encoding="utf-8")
```

### TextIO writer type annotation (project convention)
```python
# From craft_cli/messages.py and printer.py — use TextIO, not IO[str]
from typing import TextIO

def gen_docs(
    command: type[BaseCommand],
    writer: TextIO,
    template: str,
    appname: str,
    command_groups: list[CommandGroup],
) -> None: ...
```

### Callable type annotation (project convention)
```python
# From craft_cli/dispatcher.py and completion.py — use collections.abc.Callable
from collections.abc import Callable

file_prepender: Callable[[str], str] | None = None
```

### Jinja2 render with existing env (gen_docs pattern)
```python
def gen_docs(command, writer, template, appname, command_groups):
    env = _make_jinja_env()
    compiled = env.from_string(template)
    context = _build_template_context(command, appname, command_groups)
    writer.write(compiled.render(context))
```

### Jinja2 template reuse (gen_docs_tree pattern)
```python
env = _make_jinja_env()
compiled_cmd = env.from_string(templates.command_template)  # compiled once
for group in command_groups:
    for cmd in group.commands:
        if cmd.hidden:
            continue
        content = compiled_cmd.render(_build_template_context(cmd, appname, command_groups))
        ...
```

### Test: gen_docs with StringIO
```python
import io

def test_gen_docs_renders_command_name():
    writer = io.StringIO()
    group = CommandGroup(name="grp", commands=[_SomeCommand])
    gen_docs(_SomeCommand, writer, "{{ command_name }}", "myapp", [group])
    assert _SomeCommand.name in writer.getvalue()
```

### Test: gen_docs_tree with tmp_path
```python
def test_gen_docs_tree_file_output(tmp_path):
    templates = TemplateInfo("index.md", "index", "{{ command_name }}")
    group = CommandGroup(name="g", commands=[_CommandA])
    result = gen_docs_tree("app", [group], tmp_path, templates)
    assert result == ["alpha.md"]
    assert (tmp_path / "alpha.md").read_text() == "alpha"
```

### Test: hidden command excluded
```python
def test_gen_docs_tree_excludes_hidden(tmp_path):
    templates = TemplateInfo("index.md", "x", "{{ command_name }}")
    group = CommandGroup(name="g", commands=[_CommandA, _HiddenCommand])
    result = gen_docs_tree("app", [group], tmp_path, templates)
    assert "hidden-cmd.md" not in result
    assert not (tmp_path / "hidden-cmd.md").exists()
```

### Test: EXP-01 importability
```python
def test_public_symbols_importable():
    from craft_cli import ExampleInfo, FlagInfo, TemplateInfo, gen_docs, gen_docs_tree
    assert callable(gen_docs)
    assert callable(gen_docs_tree)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `os.makedirs()` | `pathlib.Path.mkdir(parents=True, exist_ok=True)` | ruff PTH added | os.makedirs flagged by linter |
| `typing.Callable` | `collections.abc.Callable` | Python 3.9+ / project convention | Must import from collections.abc |
| `typing.IO[str]` | `typing.TextIO` | Project convention | Use TextIO to match existing code |

**Deprecated/outdated:**
- `os.makedirs()`: Valid Python stdlib but ruff PTH103 flags it in this project. Use pathlib.
- `from __future__ import annotations`: Already in gendocs.py — supports `list[CommandGroup]` syntax on Python 3.10.

## Open Questions

1. **output_dir parameter type: str vs pathlib.Path**
   - What we know: REQUIREMENTS.md says "output_dir" without specifying; ruff PTH rules mandate pathlib for file operations
   - What's unclear: Whether public API should accept `str | pathlib.Path` (more flexible) or `pathlib.Path` only (stricter)
   - Recommendation: Accept `str | pathlib.Path` to be caller-friendly, normalize to `Path` internally with `pathlib.Path(output_dir)` — this is the most pragmatic choice matching common Python library patterns

2. **gen_docs_tree: file_prepender applied to index file**
   - What we know: Success Criterion 4 says "prepended to each written file's content"; index is a written file
   - What's unclear: Whether "each written file" includes the index
   - Recommendation: Yes, apply file_prepender to the index file too — "each written file" is unambiguous

3. **Encoding for file writes**
   - What we know: CONTEXT.md says "encoding handling details" is Claude's discretion
   - What's unclear: Whether to hard-code UTF-8 or make it a parameter
   - Recommendation: Hard-code `encoding="utf-8"` — standard for documentation files, no need for a parameter

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.4.2 |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/unit/test_gendocs.py -x -q` |
| Full suite command | `uv run pytest tests/unit/ -q` |
| Estimated runtime | ~0.1 seconds (current 48 tests run in 0.04s) |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| API-01 | `gen_docs()` renders markdown template with command_name, short, flags | unit | `uv run pytest tests/unit/test_gendocs.py -k "gen_docs" -x` | ✅ yes (append) |
| API-01 | `gen_docs()` renders reST template | unit | same file | ✅ yes (append) |
| API-01 | `gen_docs()` returns None | unit | same file | ✅ yes (append) |
| API-02 | `gen_docs_tree()` writes one file per non-hidden command | unit | `uv run pytest tests/unit/test_gendocs.py -k "gen_docs_tree" -x` | ✅ yes (append) |
| API-02 | `gen_docs_tree()` writes index file | unit | same file | ✅ yes (append) |
| API-02 | `gen_docs_tree()` creates output_dir if not exists | unit | same file | ✅ yes (append) |
| API-02 | `file_prepender` return value prepended to command files | unit | same file | ✅ yes (append) |
| API-02 | `file_prepender` return value prepended to index file | unit | same file | ✅ yes (append) |
| API-03 | Hidden commands absent from output files | unit | `uv run pytest tests/unit/test_gendocs.py -k "hidden" -x` | ✅ yes (append) |
| API-03 | Hidden commands absent from returned filename list | unit | same | ✅ yes (append) |
| API-04 | output_dir created via mkdir(parents=True, exist_ok=True) | unit | `uv run pytest tests/unit/test_gendocs.py -k "creates_dir" -x` | ✅ yes (append) |
| API-05 | Return value is list[str] of command filenames only (no index) | unit | same file | ✅ yes (append) |
| EXP-01 | All 5 symbols importable from craft_cli with no ImportError | unit | `uv run pytest tests/unit/test_gendocs.py -k "importable" -x` | ✅ yes (append) |
| TEST-01 | Full coverage of dataclasses, helpers, public API | unit | `uv run pytest tests/unit/test_gendocs.py -q` | ✅ yes (48 tests already pass) |

### Nyquist Sampling Rate

- **Minimum sample interval:** After every committed task → run: `uv run pytest tests/unit/test_gendocs.py -x -q`
- **Full suite trigger:** Before merging final task of any plan wave
- **Phase-complete gate:** Full suite green before `/gsd:verify-work` runs
- **Estimated feedback latency per task:** ~1 second

### Wave 0 Gaps (must be created before implementation)

None — existing test infrastructure covers all phase requirements. `tests/unit/test_gendocs.py` exists and passes. Tests for Phase 3 will be appended to the existing file following the established patterns (command helper classes at module level, test functions grouped by feature).

## Sources

### Primary (HIGH confidence)

- Direct codebase inspection — `craft_cli/gendocs.py` (current state, 218 lines)
- Direct codebase inspection — `craft_cli/__init__.py` (current exports and `__all__` pattern)
- Direct codebase inspection — `craft_cli/dispatcher.py` (BaseCommand, CommandGroup NamedTuple)
- Direct codebase inspection — `pyproject.toml` (ruff PTH rule active; pytest config; deps)
- Direct codebase inspection — `tests/unit/test_gendocs.py` (48 passing tests; patterns to follow)
- Live test run — `uv run pytest tests/unit/test_gendocs.py -q` → 48 passed in 0.04s
- Live linter check — ruff PTH rule confirmed active in project

### Secondary (MEDIUM confidence)

- Python stdlib docs — `pathlib.Path.mkdir(parents=True, exist_ok=True)` behavior
- Python stdlib docs — `io.StringIO` as TextIO-compatible writer
- Jinja2 docs — `Environment.from_string().render()` returns `str`

### Tertiary (LOW confidence)

None — all claims verified from codebase or stdlib.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified from pyproject.toml, existing imports, live test run
- Architecture: HIGH — patterns derived from existing code in gendocs.py + project conventions
- Pitfalls: HIGH — most pitfalls directly verified from linter config and CONTEXT.md constraints

**Research date:** 2026-02-23
**Valid until:** 2026-03-25 (stable library, no external dependencies changing)
