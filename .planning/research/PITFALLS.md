# Pitfalls Research — gendocs for craft-cli

**Research Type:** Pitfalls — subsequent milestone
**Scope:** Adding `craft_cli/gendocs.py`: template-driven doc generator
**Date:** 2026-02-23

---

## Summary

This document catalogues critical mistakes specific to the four intersecting domains of this
feature: adding new `BaseCommand` class-level attributes, extracting metadata from argparse
`ArgumentParser` instances, building a Jinja2 template API, and porting Go `text/template`
patterns to Python/Jinja2. Each pitfall is grounded in the actual craft-cli code.

---

## Pitfall 1 — New BaseCommand attributes break existing `create_command()` factory

**Domain:** Adding new BaseCommand attributes
**Phase:** Implementation (gendocs.py + BaseCommand extension)

### What goes wrong

`tests/factory.py:create_command()` builds command classes via `type(class_name,
(BaseCommand,), attribs)`. It does not include `examples` or `related_commands` in `attribs`.
If those new attributes are added to `BaseCommand.__init__()` with validation (as `name`,
`help_msg`, and `overview` are today), every existing test that calls `create_command()` will
either crash or silently test the wrong thing, depending on whether the validation is in
`__init__` or at access time.

The current mandatory-attribute check in `BaseCommand.__init__()` (lines 162–168 of
`dispatcher.py`) uses `getattr(self, attr_name, None) is None`. If `examples` or
`related_commands` are optional with defaults, they must be initialised as class-level defaults
on `BaseCommand` itself — not in `__init__` — otherwise subclasses that do not define them will
fail validation when instantiated by gendocs.

### Warning signs

- Tests fail at `cmd_class(app_config)` with `ValueError: Bad command configuration`.
- mypy reports `Attribute "examples" not defined on BaseCommand` when accessed in gendocs.py.
- `create_command()` factory produces commands that crash inside `gen_docs()`.

### Prevention strategy

Declare `examples: list[tuple[str, str]] = []` and `related_commands: list[str] | None = None`
as class-level attributes directly on `BaseCommand` (same pattern as `common: bool = False` and
`hidden: bool = False`). Do not add them to the mandatory-validation loop. Do not add them to
`__init__` at all. Update `create_command()` in `tests/factory.py` only if tests explicitly need
to exercise gendocs-specific behaviour.

---

## Pitfall 2 — `BaseCommand.__init__()` instantiation in gendocs requires a `config` argument

**Domain:** Adding new BaseCommand attributes / argparse extraction
**Phase:** Implementation (gendocs.py)

### What goes wrong

`gendocs.gen_docs()` and `gen_docs_tree()` need to call `command.fill_parser(parser)` to
extract flags. The completion module (`craft_cli/completion/completion.py`, lines 220–223) does
exactly this — it instantiates `cmd_cls(app_config)` and then calls `cmd.fill_parser(parser)`.
gendocs must follow the same pattern.

The trap is calling `cmd_class()` without an argument or passing `None` without verifying it is
accepted. `BaseCommand.__init__` requires a positional `config: dict[str, Any] | None` argument.
Passing nothing raises `TypeError`. Some commands may also read `self.config` during
`fill_parser()` to conditionally add arguments. Passing `None` silently skips those arguments,
producing incomplete flag documentation.

### Warning signs

- `TypeError: __init__() missing 1 required positional argument: 'config'` during
  `gen_docs_tree()`.
- Documented flags differ from the flags shown by `app help <command>`.
- Command with dynamic arguments (e.g., arguments added only when `self.config` is not None)
  shows a different flag set in generated docs than in help output.

### Prevention strategy

Match exactly what `Dispatcher.load_command()` does: accept an `app_config` parameter in both
`gen_docs()` and `gen_docs_tree()` and pass it through to `cmd_class(app_config)`. Document in
the public API that callers should pass the same `app_config` they pass to the Dispatcher so
that dynamic arguments are captured correctly. Do not hard-code `None` as the config value.

---

## Pitfall 3 — Accessing argparse internals via `parser._actions` is the established pattern but requires care

**Domain:** Extracting argparse metadata
**Phase:** Implementation (gendocs.py — FlagInfo extraction)

### What goes wrong

`parser._actions` is a private attribute. Both `dispatcher.py` (line 390) and
`craft_cli/completion/completion.py` (line 226) use it deliberately, with `# noqa: SLF001`
suppressions. The established project pattern accepts this.

The specific risk is the filter applied: `_actions` includes the automatically-added `--help`
action (`argparse._HelpAction`). Gencodo's Go equivalent (`cmd.NonInheritedFlags()`) naturally
excludes the help flag because Cobra tracks it separately. In Python, the help action appears
in `_actions` and must be explicitly excluded. Without filtering, every generated command page
will list `--help` as a flag, which is wrong because `--help` is a global option managed by the
Dispatcher, not a per-command flag.

A second risk: optional arguments with `action="store_true"` have `default=False` and a
`DefValue` equivalent of `"False"`. Optional arguments with no default have `default=None` and
produce `"None"` as the default string. The gendocs template context exposes `default_value` as
a string, so callers must decide whether to display `"None"` or suppress it.

### Warning signs

- Every generated command page shows `--help` in its Flags section.
- `default_value` for boolean flags shows `"False"` rather than being blank or omitted.
- `FlagInfo` list includes the hidden `_HelpAction` with empty `option_strings`.

### Prevention strategy

Filter `_actions` to exclude any action where `option_strings` is empty (positional arguments)
and any action of type `argparse._HelpAction`. Use `str(action.default)` for `default_value`,
matching how argparse itself formats defaults in help text. The extraction loop should be:

```python
for action in parser._actions:  # noqa: SLF001
    if not action.option_strings:
        continue  # positional, not a flag
    if isinstance(action, argparse._HelpAction):  # noqa: SLF001
        continue
    name = action.option_strings[-1].lstrip("-")
    ...
```

---

## Pitfall 4 — `_CustomArgumentParser` requires a `HelpBuilder` argument; use plain `ArgumentParser` instead

**Domain:** Extracting argparse metadata
**Phase:** Implementation (gendocs.py)

### What goes wrong

`dispatcher.py` defines `_CustomArgumentParser`, which requires a `HelpBuilder` as its first
argument and overrides `.error()` to raise `ArgumentParsingError`. gendocs does not have or need
a `HelpBuilder`. If gendocs imports and uses `_CustomArgumentParser`, it must construct a
`HelpBuilder` with at minimum an `appname`, `summary`, and `command_groups` — a full application
context that gendocs should not need to know about.

The completion module (`completion.py`, line 221) already demonstrates the correct approach: use
a plain `argparse.ArgumentParser()` with a comment explaining why the custom parser is not used.

### Warning signs

- gendocs imports `_CustomArgumentParser` from `craft_cli.dispatcher`.
- gendocs construction requires `HelpBuilder` or other Dispatcher-internal objects.
- Tests for gendocs must construct `HelpBuilder` just to extract flag metadata.

### Prevention strategy

Use `argparse.ArgumentParser()` directly in gendocs.py, exactly as the completion module does.
Accept this as the project-established pattern. Add a comment mirroring the one at line 224 of
`completion.py` explaining that the custom parser is not needed because help/error output is not
required.

---

## Pitfall 5 — Jinja2 `missingkey=error` vs `missingkey=zero` affects template portability

**Domain:** Jinja2 template API
**Phase:** Implementation (gendocs.py) / Template design

### What goes wrong

Go's `text/template` with `Option("missingkey=error")` (as gencodo uses, line 261 of
`gencodo.go`) raises an error if a template accesses a struct field that does not exist. Jinja2's
default behaviour is the opposite: accessing an undefined variable renders as an empty string
(or raises `UndefinedError` only if `undefined=jinja2.StrictUndefined`).

If gendocs uses the default `jinja2.Undefined`, templates that misspell a context variable
(e.g., `{{ command_naem }}`) will silently render as empty, producing subtly wrong output with no
error. Users will discover the problem only by reading the generated files.

Conversely, if gendocs uses `jinja2.StrictUndefined`, every template that omits any context
variable at all — including any field the user does not use — will raise `UndefinedError`. The
correct choice is `jinja2.DebugUndefined` (renders as the variable name, useful for development)
or `jinja2.StrictUndefined` (raises on access, matches gencodo's behaviour), or `jinja2.Undefined`
with explicit `undefined_behavior` documentation.

### Warning signs

- A misspelled variable in a template renders as blank without any error.
- Users report that their reST underlines (`{{ heading_len | repeat('-') }}`) are empty when
  they meant `{{ command_name | length | repeat('-') }}`.
- Template errors only discovered when reviewing output files, not during generation.

### Prevention strategy

Use `jinja2.StrictUndefined` in the Jinja2 `Environment` created by gendocs. This matches
gencodo's `missingkey=error` semantic. Document all available context variables explicitly in the
public API docstring of `gen_docs()`. Provide clear error messages that include the template
variable name that was missing and suggest the available keys.

---

## Pitfall 6 — Go `text/template` syntax is incompatible with Jinja2; template examples mislead

**Domain:** Porting Go templates to Python
**Phase:** Implementation / Template design / Documentation

### What goes wrong

The reference templates in `gencodo/examples/command.md` and `command.rst` use Go
`text/template` syntax: `{{- if .Examples }}`, `{{ range .Examples }}`, `{{ .Info }}`,
`{{ .Usage | indent 3 }}`. Jinja2 syntax is `{% if examples %}`, `{% for ex in examples %}`,
`{{ ex.info }}`, `{{ ex.usage | indent(3) }}`.

Specific incompatibilities that will cause silent failures or errors:

1. **Dot-prefix access**: Go uses `.Info` (capital, dot-prefixed); Jinja2 uses `info`
   (lowercase, no dot). If context variables are exposed with capital keys (e.g., `Info`),
   Python dict access works but violates the Python naming convention.
2. **Trim whitespace control**: Go uses `{{-` and `-}}` to trim surrounding whitespace. Jinja2
   uses `{%-` and `-%}`. A user copying a gencodo example template will get extra blank lines.
3. **`range` vs `for`**: `{{ range .Flags }}` is not valid Jinja2. `{% for flag in flags %}`
   is. A template that attempts Go-style range will render the literal text `{{ range .Flags }}`
   because Jinja2 does not parse it as control flow.
4. **Pipe arguments**: Go's `{{ .Usage | indent 3 }}` uses a space-separated argument. Jinja2
   requires `{{ usage | indent(3) }}` with parentheses. The Go form will raise a
   `TemplateSyntaxError` or silently fail depending on the Jinja2 version.
5. **`.Ref` capitalisation**: gencodo provides `.Ref` (capital R); Python convention is `ref`
   (lowercase). The PROJECT.md spec already uses lowercase (`ref`, `command_name`, etc.) — this
   is correct, but templates ported from gencodo must rename all keys.

### Warning signs

- Generated files contain literal `{{ range .Flags }}` or `{{- if .Examples }}` text.
- reST underlines are too long or too short because `heading_len` was exposed with a different
  name than the template expects.
- Pipe filters silently produce empty strings instead of indented text.

### Prevention strategy

Define context variable names using Python snake_case throughout (`ref`, `command_name`, `short`,
`long`, `synopsis`, `examples`, `flags`, `related_commands`, `heading_len`, `appname`) and
document them as different from the Go counterparts. Provide Jinja2-syntax example templates in
the project (do not link to or copy gencodo's Go examples). Validate templates at `gen_docs_tree()`
call time by doing a dry-run render with a minimal dummy context before writing any files.

---

## Pitfall 7 — Jinja2 `indent` filter behaviour differs from gencodo's `indent` function

**Domain:** Jinja2 template API / porting
**Phase:** Implementation (gendocs.py — custom filters)

### What goes wrong

Gencodo defines `indent` as:

```go
func(spaces int, ss ...string) string {
    padding := strings.Repeat(" ", spaces)
    ...
    return padding + strings.ReplaceAll(s, "\n", "\n"+padding)
}
```

It indents every line including the first. Jinja2's built-in `indent` filter by default does
NOT indent the first line (it indents only continuation lines). This matches Python's
`textwrap.indent` default. If gendocs exposes the raw Jinja2 `indent` filter, reST usage like
`{{ long | indent(3) }}` will leave the first line unindented, breaking reST code blocks that
expect consistent indentation.

Additionally, gencodo's `indent` takes `(spaces, string)` with the value as first argument; the
Jinja2 pipe convention passes the value implicitly as the filter target. The signatures are
equivalent in practice but the argument order matters if implementing a custom filter.

### Warning signs

- reST code blocks generated from multi-line flag descriptions have the first line at column 0
  and subsequent lines indented — invalid reST.
- Markdown code block content renders incorrectly because leading content is not indented.
- Unit tests that compare rendered output to expected strings fail by a leading-spaces difference.

### Prevention strategy

Override the `indent` filter in the Jinja2 Environment's `filters` dict with a version that
indents the first line too (i.e., `first=True` in Jinja2 2.x terms, or an equivalent custom
implementation). This aligns with gencodo's behaviour and what reST/Markdown generation
actually needs. Test the filter explicitly with multi-line input.

---

## Pitfall 8 — `related_commands=None` inference requires access to `command_groups` at render time

**Domain:** Adding new BaseCommand attributes / API design
**Phase:** Implementation (gendocs.py)

### What goes wrong

The PROJECT.md spec states: `related_commands: list[str] | None = None` means "auto-infer from
same CommandGroup". `HelpBuilder.get_command_help()` does this inference by iterating
`self.command_groups` to find which group the command belongs to, then listing all other commands
in that group (lines 469–479 of `helptexts.py`).

If gendocs inlines this inference without checking for hidden commands, it will include hidden
commands (those with `hidden=True`) in `related_commands`. The `HelpBuilder` excludes hidden
commands from "see also" sections; gendocs should do the same.

A second risk: if the same command class appears in multiple `CommandGroup` objects (which
`_get_commands_info()` in `dispatcher.py` explicitly prevents by raising `RuntimeError`), the
inference loop should still only match the first group. Gendocs must handle this consistently.

### Warning signs

- Generated docs show hidden alias commands in "See also" sections.
- The inferred `related_commands` list includes the command itself (off-by-one filter).
- For a command that is in no group (impossible at runtime, but a test might create this), the
  inference silently returns an empty list instead of raising an error.

### Prevention strategy

When `command.related_commands is None`, iterate `command_groups` to find the matching group and
collect `[c.name for c in group.commands if c is not type(command) and not c.hidden]`. This
mirrors `helptexts.py`'s logic. When `command.related_commands` is an explicit list (including
an empty list), use it directly without inference. Cover both branches in unit tests.

---

## Pitfall 9 — `file_prepender` is a Go pattern with no direct Python equivalent for default behaviour

**Domain:** Porting Go to Python
**Phase:** Implementation (gendocs.py)

### What goes wrong

In gencodo, `filePrepender func(string) string` is called with the output file path and its
return value is written before the template output (lines 327–329 of `gencodo.go`). When callers
pass `nil`, the Go code still calls it — this causes a nil-pointer panic in Go unless the
function checks for nil. Callers typically pass a function that returns `""` or an empty string.

In the Python port, `file_prepender=None` is specified as the default in PROJECT.md. If the
Python implementation calls `file_prepender(filename)` without checking for `None` first, it
raises `TypeError: 'NoneType' object is not callable`. The fix is straightforward but must be
explicit.

A secondary issue: the prepender receives the file path as a string. Python callers may expect
a `pathlib.Path`. Using `str(output_path)` before passing to `file_prepender` is consistent with
the Go reference but differs from idiomatic Python. Either is fine but must be documented.

### Warning signs

- `TypeError: 'NoneType' object is not callable` when `gen_docs_tree()` is called without
  passing `file_prepender`.
- Tests that pass `file_prepender=None` crash during file generation.

### Prevention strategy

Guard the call: `prepend = file_prepender(str(filename)) if file_prepender is not None else ""`.
Document the type as `Callable[[str], str] | None`. Test explicitly with `file_prepender=None`
(the common case) and with a real prepender function.

---

## Pitfall 10 — Exporting new symbols from `craft_cli/__init__.py` without updating `__all__`

**Domain:** Module API design
**Phase:** Implementation (craft_cli/__init__.py update)

### What goes wrong

`craft_cli/__init__.py` uses an explicit `__all__` list. If `gen_docs`, `gen_docs_tree`,
`TemplateInfo`, `FlagInfo`, and `ExampleInfo` are imported into `__init__.py` but not added to
`__all__`, they are technically accessible as `craft_cli.gen_docs` but will not appear in
`help(craft_cli)`, will not be picked up by star imports, and most importantly will generate
mypy/pyright warnings about implicit re-exports (`--no-implicit-reexport` is effectively enforced
by strict mypy configuration).

The inverse mistake is equally bad: adding names to `__all__` before they exist in `gendocs.py`
causes `ImportError` at module load time, breaking every downstream user immediately.

### Warning signs

- mypy reports `Module "craft_cli" does not explicitly re-export attribute "gen_docs"`.
- `from craft_cli import *` in a test does not include the gendocs symbols.
- `help(craft_cli)` at a REPL shows no entry for `gen_docs`.

### Prevention strategy

Add the import and `__all__` entry atomically in the same commit that delivers `gendocs.py`. The
import line goes after the dispatcher import (following existing ordering conventions). The
`__all__` additions go in alphabetical order as the list is currently maintained. Verify with
`python -c "import craft_cli; print(craft_cli.__all__)"` as a smoke test.

---

## Pitfall 11 — Jinja2 template environment reuse vs single-use affects autoescape and loader behaviour

**Domain:** Jinja2 template API
**Phase:** Implementation (gendocs.py)

### What goes wrong

The completion module (`completion.py`, lines 208–216) creates a `jinja2.Environment` with
`autoescape=jinja2.select_autoescape()` — which auto-escapes HTML/XML for `.html` and `.xml`
files. For `.md` and `.rst` output, `select_autoescape()` returns a function that disables
escaping (since those extensions are not in its default list), which is correct.

However, if gendocs creates its `Environment` with `autoescape=True` (escaping everything) or
copies the completion module's pattern without understanding what `select_autoescape()` does,
Markdown output will have HTML entities in place of `<`, `>`, `&`, and `"` characters. Command
synopses like `myapp build <target>` will render as `myapp build &lt;target&gt;`.

A second problem: using `jinja2.BaseLoader` or no loader when templates are provided as strings
(not files). If `TemplateInfo.command_template` is a string, `Environment.from_string()` is
needed, not `env.get_template()`. Using `get_template()` on a string-based template raises
`TemplateNotFound`.

### Warning signs

- Rendered Markdown or reST contains `&lt;` or `&gt;` instead of `<` and `>`.
- `jinja2.TemplateNotFound` raised when `command_template` is a string passed directly.
- HTML entities appear in `<target>` style positional argument documentation.

### Prevention strategy

Use `autoescape=False` (or `autoescape=jinja2.select_autoescape([])`) for the gendocs
Environment. Templates are strings, so use `env.from_string(template_content)` not
`env.get_template(filename)`. Keep the Environment construction local to each
`gen_docs()` call (or create it once in `gen_docs_tree()` and pass it down) with explicit
`undefined=jinja2.StrictUndefined` (see Pitfall 5).

---

## Pitfall 12 — `synopsis` field: gencodo has `cmd.UseLine()`, craft-cli has no direct equivalent

**Domain:** Porting Go to Python / argparse metadata extraction
**Phase:** Implementation (gendocs.py)

### What goes wrong

Gencodo provides `Synopsis: cmd.UseLine()` which returns the full usage line as Cobra generates
it (e.g., `myapp build [flags]`). craft-cli has no equivalent method. `HelpBuilder.get_command_help()`
constructs this as `f"{self.appname} {command.name} [options]"` (line 465 of `helptexts.py`) with
positional arguments appended.

If gendocs reconstructs the synopsis from the argparse `ArgumentParser` using `parser.format_usage()`,
it will include `usage:` prefix and argparse-formatted argument names that differ from what
`HelpBuilder` produces. If gendocs instead replicates the `HelpBuilder` logic, it becomes
coupled to helptexts internals.

### Warning signs

- `synopsis` in the template context reads `usage: myapp build [-h] target` (argparse format)
  rather than `myapp build [options] <target>` (craft-cli format).
- The `synopsis` includes `[-h]` which is the argparse help flag that craft-cli hides.

### Prevention strategy

Construct `synopsis` explicitly from `appname` and `command.name`, mirroring `HelpBuilder`'s
pattern: `f"{appname} {command.name} [options]"` with positional argument names appended from
non-option actions in `parser._actions`. Do not call `parser.format_usage()` — its output is
argparse-formatted and inconsistent with what craft-cli users expect. Document the construction
logic in the gendocs module.

---

## Phase Mapping

| Pitfall | Phase |
|---------|-------|
| 1 — `create_command()` factory breaks | Implementation: `BaseCommand` attribute addition |
| 2 — `config` argument required at instantiation | Implementation: `gendocs.py` |
| 3 — `_actions` filter: `--help` flag leaks | Implementation: `FlagInfo` extraction |
| 4 — Use plain `ArgumentParser`, not `_CustomArgumentParser` | Implementation: `gendocs.py` |
| 5 — `StrictUndefined` vs silent empty render | Implementation: Jinja2 `Environment` setup |
| 6 — Go syntax incompatible with Jinja2 | Implementation + Template design |
| 7 — Jinja2 `indent` skips first line | Implementation: custom `indent` filter |
| 8 — `related_commands=None` inference excludes hidden | Implementation: inference logic |
| 9 — `file_prepender=None` guard missing | Implementation: `gen_docs_tree()` |
| 10 — `__all__` update atomic with import | Implementation: `__init__.py` update |
| 11 — `autoescape` corrupts `<target>` in synopsis | Implementation: Jinja2 `Environment` setup |
| 12 — `synopsis` via `parser.format_usage()` is wrong format | Implementation: synopsis construction |

---

*Research complete: 2026-02-23*
