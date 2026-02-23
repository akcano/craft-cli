# craft-cli gendocs

## What This Is

craft-cli is a Python library for building Canonical-style CLI applications. This project adds
`craft_cli/gendocs.py`: a template-driven reference documentation generator for craft-cli
applications, inspired by the gencodo library for Go/Cobra. It generates per-command files (Markdown
or reST) plus an index file, using user-supplied Jinja2 templates and structured command data.

## Core Value

Given a set of command groups and Jinja2 templates, generate well-structured reference documentation
files on disk — one file per command, plus an index — matching exactly what the user's template
specifies.

## Requirements

### Validated

- ✓ Command dispatch via `Dispatcher`, `BaseCommand`, `CommandGroup` — existing
- ✓ Terminal help generation (`HelpBuilder`, plain + markdown) — existing
- ✓ Shell completion generation (`craft_cli/completion/`) using Jinja2 — existing
- ✓ `BaseCommand` attributes: `name`, `help_msg`, `overview`, `common`, `hidden` — existing

### Active

- [ ] `craft_cli/gendocs.py` module with `gen_docs()` and `gen_docs_tree()` module-level functions
- [ ] `TemplateInfo` dataclass: `index_file_name`, `index_template`, `command_template`
- [ ] `gen_docs(command, writer, template, appname, command_groups)` — renders one command to a writer
- [ ] `gen_docs_tree(appname, command_groups, output_dir, templates, file_prepender=None)` — writes whole command tree to disk
- [ ] Jinja2 template context: `ref`, `command_name`, `short`, `long`, `synopsis`, `examples`, `flags`, `related_commands`, `heading_len`, `appname`
- [ ] `FlagInfo` named tuple/dataclass: `name`, `usage`, `default_value` — extracted via argparse
- [ ] `ExampleInfo` named tuple/dataclass: `info`, `usage` — from `BaseCommand.examples`
- [ ] New `BaseCommand.examples: list[tuple[str, str]]` attribute (description, command_line) — defaults to `[]`
- [ ] New `BaseCommand.related_commands: list[str] | None` attribute — `None` = auto-infer from same CommandGroup
- [ ] Built-in Jinja2 template utility filters: `indent(n)`, `repeat(char, n)` (for reST underlines)
- [ ] `gendocs` public symbols exported from `craft_cli/__init__.py`
- [ ] Full test coverage in `tests/unit/test_gendocs.py`

### Out of Scope

- Changes to `HelpBuilder` or existing terminal help — not modified
- An `ExampleParser` that parses raw strings (like gencodo) — examples are structured from the start
- Async/streaming output — synchronous file writes only
- Any output format enum in gendocs — format is purely a function of which template the user provides

## Context

- Reference implementation: `../gencodo/gencodo.go` (Go/Cobra, `text/template`)
- Example templates in `../gencodo/examples/` showing command.md and command.rst patterns
- Jinja2 is already used in `craft_cli/completion/` — safe to add as a direct dependency
- `BaseCommand.__init__()` already validates mandatory attributes; new optional attributes follow the same pattern
- argparse parser built via `command.fill_parser(parser)` — gendocs instantiates its own ArgumentParser to extract flags (same approach as Dispatcher.load_command)
- reST underlines need `heading_len` (len of command_name) — provided to template, user uses `repeat` filter

## Constraints

- **Tech stack**: Python, Jinja2 (already in ecosystem), no new deps beyond Jinja2
- **Compatibility**: New module only; no changes to existing public API surface
- **Testing**: Matches existing test patterns in `tests/unit/` (pytest, no integration test needed for gendocs)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Separate `gendocs.py` module, not extending `HelpBuilder` | HelpBuilder is terminal-first (returns strings); gendocs writes files, different contract entirely | — Pending |
| Module-level functions (not class), matching gencodo's Go API | Consistent with reference impl; simpler for users who don't need stateful generator | — Pending |
| Jinja2 templates (not Go text/template, not string.Template) | Most capable Python engine; already in Canonical ecosystem (craft_cli/completion uses it) | — Pending |
| Structured `examples` attribute (not raw string parsing) | Avoids fragile heuristic parsing; Python callers can always provide structured data | — Pending |
| `related_commands=None` falls back to same-group inference | Matches existing `other_command_names` logic; explicit override available when needed | — Pending |

---
*Last updated: 2026-02-23 after initialization*
