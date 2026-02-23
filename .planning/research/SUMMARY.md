# Project Research Summary

**Project:** craft-cli gendocs — template-driven CLI reference documentation generator
**Domain:** Python library module — argparse metadata extraction + Jinja2 template rendering
**Researched:** 2026-02-23
**Confidence:** HIGH

## Executive Summary

This project adds `craft_cli/gendocs.py`, a new module that generates reference documentation for craft-cli-based applications by extracting metadata from `BaseCommand` subclasses and rendering Jinja2 templates supplied by the caller. The pattern is well-established: a Go reference implementation (gencodo) exists and defines the full feature set, the target codebase already uses Jinja2 in `craft_cli/completion/`, and the argparse introspection approach (`parser._actions`) is already in use in two existing modules. No new runtime dependencies are required. The entire feature can be delivered in a single file (`gendocs.py`) with a companion test file.

The recommended approach is a direct Python port of gencodo's design: two public functions (`gen_docs()` for single-command rendering, `gen_docs_tree()` for whole-tree file output), three dataclasses (`TemplateInfo`, `FlagInfo`, `ExampleInfo`), a Jinja2 `Environment` with `StrictUndefined` and two custom filters (`indent` with first-line indentation, `repeat` for reST underlines), and minimal additions to `BaseCommand` (two class-level optional attributes: `examples` and `related_commands`). Format agnosticism — the defining differentiator over cobra/doc, sphinx-click, and mkdocs-click — is achieved by requiring the caller to supply all templates rather than hardcoding any output format.

The key risks cluster around implementation details, not design: the `--help` flag leaks into flag lists if argparse `_actions` is not filtered correctly; Jinja2's `indent` filter skips the first line by default (incompatible with reST); Go `text/template` syntax is incompatible with Jinja2 (users copying gencodo examples verbatim will get errors); and `autoescape=True` would corrupt `<target>` placeholders in synopses. All twelve identified pitfalls have clear, concrete prevention strategies. None require architectural changes.

## Key Findings

### Recommended Stack

The stack is entirely determined by what craft-cli already uses. Jinja2 3.1.6 is already locked in `uv.lock` and declared in `pyproject.toml` as `>=3.1.5`. `argparse`, `dataclasses`, and `pathlib` are stdlib. No `uv add` is needed. The only implementation decision is configuration: use `jinja2.Environment(autoescape=False, undefined=jinja2.StrictUndefined, trim_blocks=True, lstrip_blocks=True)` and register two custom filters. Use `env.from_string()` for caller-supplied template strings (not `FileSystemLoader`).

**Core technologies:**
- Jinja2 3.1.6: template rendering — already a direct runtime dependency; `from_string()` + `StrictUndefined` is the right configuration for doc generation
- argparse (stdlib): flag metadata extraction via `parser._actions` — established project pattern used in both `dispatcher.py` and `completion.py`; requires `# noqa: SLF001`
- dataclasses (stdlib): `FlagInfo`, `ExampleInfo`, `TemplateInfo` value objects — codebase-wide pattern for mutable value objects with optional fields and `__post_init__` validation
- pathlib (stdlib): output directory handling in `gen_docs_tree()` — project-wide standard

**What NOT to use:** `sphinx-argparse`, `sphinx-click`, `string.Template`, `mako`, `FileSystemLoader` for `TemplateInfo` strings, `autoescape=True`, `NamedTuple` for `TemplateInfo`.

### Expected Features

The MVP feature set maps exactly to what gencodo ships, translated to Python idioms. All MVP features are LOW-to-MEDIUM complexity and fit in a single implementation phase. craft-cli has one structural advantage over all competitors: `BaseCommand.examples` is already a `list[tuple[str, str]]` (structured), eliminating the heuristic example parsing that gencodo requires.

**Must have (table stakes):**
- `gen_docs(command, writer, template, appname, command_groups)` — single-command renderer, the atomic unit
- `gen_docs_tree(appname, command_groups, output_dir, templates, file_prepender=None)` — whole-tree file writer, the primary entry point
- `TemplateInfo` dataclass with `index_file_name`, `index_template`, `command_template`
- Full template context: `ref`, `command_name`, `short`, `long`, `synopsis`, `examples`, `flags`, `related_commands`, `heading_len`, `appname`
- `FlagInfo(name, usage, default_value)` — extracted via `fill_parser()` on a throwaway `ArgumentParser`
- `ExampleInfo(info, usage)` — from `BaseCommand.examples` structured tuples (no parsing)
- `BaseCommand.examples` and `BaseCommand.related_commands` class-level optional attributes
- Hidden command filtering — skip `BaseCommand.hidden == True` in tree walk
- Built-in Jinja2 filters: `indent(n)` (first line included), `repeat(char, n)`
- `file_prepender` callback — optional, defaults to no-op
- `heading_len` context variable — `len(command_name)` pre-computed for reST underlines
- Public export from `craft_cli/__init__.py` — `__all__` updated atomically

**Should have (competitive):**
- `related_commands` auto-inference from same `CommandGroup` siblings (excluding hidden commands) — differentiates from every competitor
- `CommandGroup` awareness in index template context — no other tool understands command groups
- `replace_spaces` Jinja2 filter (P2 — trivial once filter mechanism exists)
- `TemplateInfo` validation with clear `ValueError` messages (P2 — add when users report confusing Jinja2 errors)

**Defer (v2+):**
- Multiple `TemplateInfo` sets in one call (both `.md` and `.rst` simultaneously)
- `common` command prioritisation in index context
- Man page template support (documentation-only change, no code required)

### Architecture Approach

The architecture is a single module (`craft_cli/gendocs.py`) with two public functions, three public dataclasses, and four private helpers. The function call hierarchy is: `gen_docs_tree()` orchestrates the tree walk and calls `gen_docs()` per command; `gen_docs()` calls `_extract_flags()`, `_infer_related()`, and `_build_template_context()` then renders via Jinja2. No subpackage, no bundled template files, no Dispatcher coupling. Two minimal additions to `BaseCommand` in `dispatcher.py` (class-level defaults only — no `__init__` changes, no validation impact). The architecture research provides a concrete 10-step build order with dependency sequencing.

**Major components:**
1. `TemplateInfo` / `FlagInfo` / `ExampleInfo` dataclasses — value objects carrying all structured data; `TemplateInfo` has `__post_init__` validation
2. `_extract_flags()` / `_infer_related()` / `_build_template_context()` — private helpers that assemble the Jinja2 context dict from `BaseCommand` introspection
3. `gen_docs()` — renders one command to any `IO[str]` writer using the command template; testable without filesystem
4. `gen_docs_tree()` — orchestrates the full tree walk, calls `gen_docs()` per non-hidden command, writes files to disk, renders the index last
5. Jinja2 `Environment` — created once per `gen_docs_tree()` call with `StrictUndefined`, `autoescape=False`, `trim_blocks=True`, and custom `indent`/`repeat` filters

### Critical Pitfalls

1. **`--help` flag leaks into `FlagInfo` list** — filter `parser._actions` to exclude `argparse._HelpAction` instances and entries with empty `option_strings`; without this every generated page lists `--help` as a command-specific flag
2. **Jinja2 `indent` skips first line by default** — override the `indent` filter in the Environment's `filters` dict with `first=True` equivalent; gencodo's Go `indent` indents all lines including the first; mismatched behaviour breaks reST code blocks
3. **`autoescape` corrupts angle brackets in synopsis** — use `autoescape=False` with `# noqa: S701`; `autoescape=True` renders `<target>` as `&lt;target&gt;` in Markdown/reST output
4. **New `BaseCommand` attributes break `create_command()` factory** — declare `examples` and `related_commands` as class-level attributes with defaults on `BaseCommand` itself (same pattern as `common`/`hidden`); do not add them to `__init__` validation loop
5. **`synopsis` via `parser.format_usage()` produces wrong format** — construct synopsis explicitly as `f"{appname} {command.name} [options]"` mirroring `HelpBuilder`; `format_usage()` output includes `usage:` prefix and argparse-formatted names that differ from craft-cli conventions
6. **`file_prepender=None` guard missing** — guard with `prepend = file_prepender(str(filename)) if file_prepender is not None else ""`; calling `None` as a function raises `TypeError`
7. **`related_commands` inference includes hidden siblings** — mirror `HelpBuilder`'s logic: filter with `not c.hidden` and exclude the command itself when inferring from the same `CommandGroup`
8. **`__all__` update must be atomic with `gendocs.py` creation** — adding names to `__all__` before the module exists causes `ImportError` at import time; adding the import without updating `__all__` causes mypy `--no-implicit-reexport` errors

## Implications for Roadmap

Based on the architecture research's 10-step build order and the pitfall phase mapping, the natural implementation sequence is bottom-up through the dependency graph. All work is contained in one implementation phase — there are no external API integrations, no infrastructure dependencies, and no open design questions that require prototyping. The pitfalls all occur within a single phase and are mitigated by following the established patterns from `completion.py`.

### Phase 1: Data Structures and BaseCommand Extension

**Rationale:** `FlagInfo`, `ExampleInfo`, and `TemplateInfo` dataclasses have no dependencies. `BaseCommand` attribute additions must exist before any extraction code can be written or tested. This is the foundation everything else reads from.
**Delivers:** `FlagInfo`, `ExampleInfo`, `TemplateInfo` (with `__post_init__` validation); `BaseCommand.examples = []` and `BaseCommand.related_commands = None` class-level defaults in `dispatcher.py`
**Addresses:** Table-stakes features `ExampleInfo`, `TemplateInfo`, structured examples; MVP checklist items 3, 7, 8
**Avoids:** Pitfall 1 (class-level defaults, not `__init__` additions); Pitfall 10 (defers `__init__.py` export until implementation is complete)

### Phase 2: Private Helpers (Argparse Extraction, Related Command Inference, Context Building)

**Rationale:** These helpers have no public API — they can be implemented and tested independently before the public functions exist. Isolating them makes the pitfall mitigations testable in isolation.
**Delivers:** `_extract_flags()`, `_infer_related()`, `_build_template_context()`, `_make_jinja_env()` with custom filters; full unit test coverage for each helper
**Uses:** Jinja2 `Environment` with `StrictUndefined`, `autoescape=False`, custom `indent`/`repeat` filters; argparse `_actions` extraction with `# noqa: SLF001`
**Avoids:** Pitfall 2 (`app_config` passed through, not hard-coded to `None`); Pitfall 3 (`--help` action filtered); Pitfall 4 (plain `ArgumentParser`, not `_CustomArgumentParser`); Pitfall 5 (`StrictUndefined`); Pitfall 7 (first-line-inclusive `indent` filter); Pitfall 8 (hidden sibling exclusion); Pitfall 11 (`autoescape=False`); Pitfall 12 (synopsis constructed explicitly)

### Phase 3: Public Functions and Module Exports

**Rationale:** `gen_docs()` and `gen_docs_tree()` compose the helpers from Phase 2. Implementing them last means they can be built from fully-tested components. `__init__.py` export is the final step.
**Delivers:** `gen_docs()` (writer-based, filesystem-free), `gen_docs_tree()` (full tree walk with `file_prepender` support, index rendering), `craft_cli/__init__.py` extended `__all__`; integration tests in `test_gendocs.py`
**Implements:** All public API surface; `file_prepender=None` guard; index template rendering with `{"files": [...]}` context
**Avoids:** Pitfall 6 (Jinja2 example templates provided, not Go templates); Pitfall 9 (`file_prepender` None guard); Pitfall 10 (`__all__` update atomic with module creation)

### Phase Ordering Rationale

- Dependency direction is strict: dataclasses have no dependencies; helpers depend on dataclasses and BaseCommand; public functions depend on helpers. Bottom-up ordering eliminates the need to mock or stub intermediate layers during development.
- All pitfalls are implementation-level (not design-level), which means following the build order and the prevention strategies from PITFALLS.md is sufficient mitigation — no architectural pivots are needed mid-implementation.
- The three phases map naturally to three commits or three PR checkpoints, each independently reviewable and testable.

### Research Flags

Phases with standard patterns (skip `/gsd:research-phase` during planning):
- **Phase 1:** Dataclass and BaseCommand attribute patterns are fully established in the existing codebase; no research needed
- **Phase 2:** argparse extraction pattern is already in `completion.py`; Jinja2 filter API is documented and stable; all pitfall mitigations are concrete and specific
- **Phase 3:** Public function structure mirrors gencodo exactly; `__init__.py` export pattern is established

No phase requires deeper research during planning. The reference implementation (gencodo) provides complete design validation. All open questions were resolved during this research.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Verified against locked `uv.lock`, `pyproject.toml`, existing codebase usage in `completion.py` and `dispatcher.py`; no new dependencies |
| Features | HIGH | Full competitor analysis performed; gencodo reference implementation provides authoritative feature set; craft-cli `BaseCommand` API verified directly |
| Architecture | HIGH | Build order derived from actual code dependency graph; component boundaries confirmed against existing module structure; anti-patterns identified from real code paths |
| Pitfalls | HIGH | Every pitfall is grounded in specific line numbers from the actual codebase (`dispatcher.py`, `completion.py`, `helptexts.py`); prevention strategies are concrete and verifiable |

**Overall confidence:** HIGH

### Gaps to Address

- **`app_config` argument threading:** Pitfall 2 identifies that commands may conditionally add flags based on `self.config`. The correct mitigation is to accept and thread `app_config` through `gen_docs()` and `gen_docs_tree()`. The public API design decision (whether `app_config` is a required or optional parameter) should be confirmed against PROJECT.md before implementation begins.
- **`synopsis` positional argument formatting:** The exact format for positional arguments in the synopsis (`<target>` vs `TARGET` vs `target`) is not specified in PROJECT.md. `HelpBuilder` uses `action.metavar` with an `isinstance(str)` assertion. This edge case should be tested against real craft-cli commands (e.g., snapcraft, charmcraft) to confirm the expected format.
- **Jinja2 `indent` filter signature:** The custom `indent` override must have `first=True` to match gencodo behaviour, but the Jinja2 3.1 built-in `indent` filter's `first` parameter default changed between versions. Verify the override against Jinja2 3.1.6 specifically before shipping.

## Sources

### Primary (HIGH confidence)

- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/dispatcher.py` — `BaseCommand`, `CommandGroup`, `_CustomArgumentParser`, mandatory attribute validation pattern
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/completion/completion.py` — argparse extraction pattern (lines 219-228), Jinja2 `Environment` setup (lines 208-216)
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/helptexts.py` — synopsis construction, `HIDDEN` identity-check pattern, `related_commands` inference logic
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/craft_cli/__init__.py` — `__all__` extension pattern
- `/home/artem.konev@canonical.com/Documents/craft-cli-akcano/pyproject.toml` + `uv.lock` — Jinja2 `>=3.1.5` constraint, 3.1.6 lock, ruff `S701` rule
- `/home/artem.konev@canonical.com/Documents/gencodo/gencodo.go` — reference implementation: all struct definitions, `funcMap`, template context field names, `filePrepender` pattern
- `/home/artem.konev@canonical.com/Documents/gencodo/examples/command.md` + `command.rst` — canonical template examples (Go syntax, to be translated to Jinja2)
- `/websites/jinja_palletsprojects_en_stable` — `Environment` constructor parameters, `filters` dict, `StrictUndefined`, built-in `indent` filter behaviour

### Secondary (MEDIUM confidence)

- sphinx-click documentation — competitor feature comparison
- mkdocs-click GitHub — competitor feature comparison
- cobra/doc Go package (pkg.go.dev) — competitor feature comparison

---
*Research completed: 2026-02-23*
*Ready for roadmap: yes*
