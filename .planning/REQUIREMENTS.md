# Requirements: craft-cli gendocs

**Defined:** 2026-02-23
**Core Value:** Given command groups and Jinja2 templates, generate per-command reference docs files plus an index — exactly what the template specifies, nothing more.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Data Structures

- [x] **DATA-01**: `FlagInfo` dataclass with `name: str`, `usage: str`, `default_value: str`
- [x] **DATA-02**: `ExampleInfo` dataclass with `info: str`, `usage: str`
- [x] **DATA-03**: `TemplateInfo` dataclass with `index_file_name: str`, `index_template: str`, `command_template: str`, validated via `__post_init__` (all fields must be non-empty)
- [x] **DATA-04**: `BaseCommand` gains class-level `examples: list[tuple[str, str]]` attribute defaulting to `[]`
- [x] **DATA-05**: `BaseCommand` gains class-level `related_commands: list[str] | None` attribute defaulting to `None`

### Private Helpers

- [x] **HELP-01**: `_extract_flags(command_class)` instantiates `argparse.ArgumentParser()`, calls `fill_parser()`, iterates `parser._actions`, skips `_HelpAction` and `argparse.SUPPRESS` help, returns `list[FlagInfo]`
- [x] **HELP-02**: `_infer_related(command, command_groups)` returns `related_commands` if set, otherwise names of other non-hidden commands in the same `CommandGroup`
- [x] **HELP-03**: `_build_template_context(command, appname, command_groups)` returns a `dict` with all template variables: `ref`, `command_name`, `short`, `long`, `synopsis`, `examples`, `flags`, `related_commands`, `heading_len`, `appname`
- [x] **HELP-04**: `_make_jinja_env()` creates a Jinja2 `Environment` with `autoescape=False`, `undefined=StrictUndefined`, `trim_blocks=True`, `lstrip_blocks=True`, `keep_trailing_newline=True`, and custom filters: `indent` (indents ALL lines including first), `repeat`

### Public API

- [x] **API-01**: `gen_docs(command, writer, template, appname, command_groups)` renders a single command to any `IO` writer using the provided Jinja2 template string
- [x] **API-02**: `gen_docs_tree(appname, command_groups, output_dir, templates, file_prepender=None)` iterates all non-hidden commands, calls `gen_docs()` for each, writes files to `output_dir`, generates index file; `file_prepender` is optional callable `(filename: str) -> str`
- [x] **API-03**: Hidden commands (`.hidden = True`) are excluded from `gen_docs_tree()` output
- [x] **API-04**: `output_dir` is created via `os.makedirs(exist_ok=True)` if it doesn't exist
- [x] **API-05**: `gen_docs_tree()` returns `list[str]` of generated filenames (for index template's `.files` context)

### Exports & Integration

- [x] **EXP-01**: `FlagInfo`, `ExampleInfo`, `TemplateInfo`, `gen_docs`, `gen_docs_tree` added to `craft_cli/__init__.py` `__all__`

### Testing

- [x] **TEST-01**: Unit tests in `tests/unit/test_gendocs.py` covering: `FlagInfo`/`ExampleInfo`/`TemplateInfo` construction and validation, `_extract_flags()` with real argparse parsers, `_infer_related()` with and without explicit `related_commands`, `_build_template_context()` full context dict, `gen_docs()` markdown and reST template rendering, `gen_docs_tree()` file output, hidden command exclusion, `file_prepender` callback

## v2 Requirements

### Enhanced Features

- **V2-01**: `CommandGroup` context exposed to index template (group name, commands list per group)
- **V2-02**: Async I/O variant of `gen_docs_tree()` for large command trees
- **V2-03**: Watch mode — regenerate on `BaseCommand` source changes

## Out of Scope

| Feature | Reason |
|---------|--------|
| Built-in default templates | User supplies all templates; no bundled styles to maintain |
| HTML/PDF output | Template determines format; HTML/PDF are Sphinx/pandoc concerns |
| Heuristic example string parsing (like gencodo's ExampleParser) | Python callers declare structured examples directly — no parsing needed |
| Format auto-detection from file extension | Template determines output; format enum would add nothing |
| Global flags in per-command docs | Caller can include them in index template if needed |
| Plugin/hook system for template context mutation | Over-engineering; caller controls templates |
| Changes to HelpBuilder or existing terminal help | Entirely separate concerns |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| DATA-01 | Phase 1 | Complete |
| DATA-02 | Phase 1 | Complete |
| DATA-03 | Phase 1 | Complete |
| DATA-04 | Phase 1 | Complete |
| DATA-05 | Phase 1 | Complete |
| HELP-01 | Phase 2 | Complete |
| HELP-02 | Phase 2 | Complete |
| HELP-03 | Phase 2 | Complete |
| HELP-04 | Phase 2 | Complete |
| API-01 | Phase 3 | Complete |
| API-02 | Phase 3 | Complete |
| API-03 | Phase 3 | Complete |
| API-04 | Phase 3 | Complete |
| API-05 | Phase 3 | Complete |
| EXP-01 | Phase 3 | Complete |
| TEST-01 | Phase 3 | Complete |

**Coverage:**
- v1 requirements: 16 total
- Mapped to phases: 16
- Unmapped: 0 ✓

---
*Requirements defined: 2026-02-23*
*Last updated: 2026-02-23 after roadmap creation*
