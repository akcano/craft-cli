# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-02-23)

**Core value:** Given command groups and Jinja2 templates, generate per-command reference doc files plus an index — exactly what the template specifies, nothing more.
**Current focus:** Phase 2 - Private Helpers

## Current Position

Phase: 2 of 3 (Private Helpers)
Plan: 2 of 2 in current phase
Status: In progress
Last activity: 2026-02-23 — Completed plan 02-01 (_extract_flags, _make_jinja_env private helpers)

Progress: [████░░░░░░] 40%

## Performance Metrics

**Velocity:**
- Total plans completed: 3
- Average duration: ~5 min
- Total execution time: ~14 min

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01-data-structures | 2/4 | ~6 min | ~3 min |
| 02-private-helpers | 1/2 | ~8 min | ~8 min |

**Recent Trend:**
- Last 5 plans: 02-01, 01-02, 01-01
- Trend: Fast (TDD with argparse/jinja2)

*Updated after each plan completion*

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- [Setup]: Separate gendocs.py module, not extending HelpBuilder — different contract (file output vs string return)
- [Setup]: Module-level functions (not class) matching gencodo Go API
- [Setup]: Jinja2 templates (not string.Template) — already in ecosystem via craft_cli/completion/
- [Setup]: Structured examples attribute (list[tuple[str, str]]) — no heuristic parsing needed
- [Setup]: related_commands=None falls back to same-group sibling inference
- [Phase 01-data-structures]: No __init__ validation for examples/related_commands — doc-gen consumers validate at use time
- [Phase 01-data-structures]: related_commands=None means infer-from-group; [] means explicitly empty (no cross-references)
- [01-01]: Use setattr() not object.__setattr__() in tests to verify frozen dataclass behavior
- [01-01]: TemplateInfo strips whitespace for emptiness check but does not store stripped value (pure validation)
- [01-01]: __all__ in alphabetical order: ["ExampleInfo", "FlagInfo", "TemplateInfo"]
- [02-01]: add_help=False on parser so --help action never appears in _extract_flags output (no isinstance check needed)
- [02-01]: blank kwarg in _indent made keyword-only to satisfy ruff FBT001/FBT002 rules
- [02-01]: S701 noqa on autoescape=False line specifically (not on Environment() constructor line)
- [02-01]: _extract_flags and _make_jinja_env not added to __all__ — private implementation detail

### Pending Todos

None yet.

### Blockers/Concerns

- [Research flag] app_config argument threading: whether gen_docs() and gen_docs_tree() should accept optional app_config for commands that conditionally add flags based on self.config — confirm before Phase 2 implementation begins
- [Research flag] synopsis positional argument format: exact format for positionals (<target> vs TARGET) — test against real craft-cli commands before Phase 3

## Session Continuity

Last session: 2026-02-23
Stopped at: Completed 02-01-PLAN.md (_extract_flags and _make_jinja_env private helpers)
Resume file: None
