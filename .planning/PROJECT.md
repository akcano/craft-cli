# craft-cli gendocs

## What This Is

craft-cli is a Python library for building Canonical-style CLI applications. The `craft_cli/gendocs.py`
module is a template-driven reference documentation generator that produces per-command Markdown or reST
files plus an index, using user-supplied Jinja2 templates and structured command data. Inspired by
gencodo (Go/Cobra), adapted for Python/argparse.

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
- ✓ `FlagInfo`, `ExampleInfo`, `TemplateInfo` frozen dataclasses — v1.0
- ✓ `BaseCommand.examples` and `BaseCommand.related_commands` attributes — v1.0
- ✓ `_extract_flags()` argparse metadata extraction — v1.0
- ✓ `_infer_related()` sibling command discovery — v1.0
- ✓ `_build_template_context()` full Jinja2 context builder — v1.0
- ✓ `_make_jinja_env()` with StrictUndefined, custom filters — v1.0
- ✓ `gen_docs()` single-command rendering to IO writer — v1.0
- ✓ `gen_docs_tree()` full documentation tree generation — v1.0
- ✓ Hidden command exclusion from gen_docs_tree() output — v1.0
- ✓ output_dir auto-creation — v1.0
- ✓ Public exports from `craft_cli/__init__.py` — v1.0
- ✓ Full test coverage (65 tests in test_gendocs.py) — v1.0

### Active

(None — next milestone not yet defined)

### Out of Scope

- Changes to `HelpBuilder` or existing terminal help — not modified
- An `ExampleParser` that parses raw strings (like gencodo) — examples are structured from the start
- Async/streaming output — synchronous file writes only
- Any output format enum in gendocs — format is purely a function of which template the user provides
- Built-in default templates — user supplies all templates; no bundled styles to maintain
- HTML/PDF output — template determines format; HTML/PDF are Sphinx/pandoc concerns

## Context

Shipped v1.0 with 1,244 LOC Python (294 gendocs.py + 950 test_gendocs.py).
Tech stack: Python, Jinja2, argparse, pytest.
Reference implementation: gencodo (Go/Cobra) — design validated, all patterns adapted.
726 total unit tests pass with zero regressions. Ruff clean.

## Constraints

- **Tech stack**: Python, Jinja2 (already in ecosystem), no new deps beyond Jinja2
- **Compatibility**: New module only; no changes to existing public API surface
- **Testing**: Matches existing test patterns in `tests/unit/` (pytest)

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Separate `gendocs.py` module, not extending `HelpBuilder` | HelpBuilder is terminal-first (returns strings); gendocs writes files, different contract entirely | ✓ Good |
| Module-level functions (not class), matching gencodo's Go API | Consistent with reference impl; simpler for users who don't need stateful generator | ✓ Good |
| Jinja2 templates (not Go text/template, not string.Template) | Most capable Python engine; already in Canonical ecosystem (craft_cli/completion uses it) | ✓ Good |
| Structured `examples` attribute (not raw string parsing) | Avoids fragile heuristic parsing; Python callers can always provide structured data | ✓ Good |
| `related_commands=None` falls back to same-group inference | Matches existing `other_command_names` logic; explicit override available when needed | ✓ Good |
| `add_help=False` on parser in _extract_flags | Avoids --help in flag list without isinstance check | ✓ Good |
| gen_docs_tree compiles templates once before loop | Performance optimization; single compilation serves all commands | ✓ Good |
| file_prepender applied to both command files AND index | Consistent behavior; caller controls all file headers | ✓ Good |
| Return value is command filenames only (index excluded) | Index filename is deterministic from TemplateInfo; return value for iteration | ✓ Good |

---
*Last updated: 2026-02-23 after v1.0 milestone*
