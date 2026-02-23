---
phase: 02-private-helpers
plan: "01"
subsystem: documentation
tags: [argparse, jinja2, gendocs, private-helpers, tdd]

# Dependency graph
requires:
  - phase: 01-data-structures
    provides: FlagInfo dataclass used as return type for _extract_flags

provides:
  - _extract_flags(command_class) converts argparse metadata to list[FlagInfo]
  - _make_jinja_env() returns configured Jinja2 Environment with custom filters

affects: [02-02-build-template-context, 02-03-public-api]

# Tech tracking
tech-stack:
  added: [jinja2.Environment, jinja2.StrictUndefined, jinja2.filters.do_indent, argparse.ArgumentParser]
  patterns:
    - "Private helpers with _ prefix; not added to __all__"
    - "add_help=False parser to avoid --help action leaking into flag extraction"
    - "SLF001 noqa on parser._actions access (private argparse attribute)"
    - "S701 noqa on autoescape=False (intentional for doc generation)"
    - "Boolean filter args as keyword-only to satisfy FBT001/FBT002"

key-files:
  created: []
  modified:
    - craft_cli/gendocs.py
    - tests/unit/test_gendocs.py

key-decisions:
  - "add_help=False on parser so --help action never appears in _extract_flags output (no isinstance check needed)"
  - "blank kwarg in _indent made keyword-only to satisfy ruff FBT001/FBT002 rules"
  - "S701 noqa on autoescape=False line specifically (not on Environment() constructor line)"
  - "_extract_flags and _make_jinja_env not added to __all__ — private implementation detail"

patterns-established:
  - "TDD RED commit before implementation: test(02-01): add failing tests"
  - "All ruff lint issues fixed before commit (S701, FBT001/FBT002, I001)"
  - "Import sorting: stdlib first, then third-party (jinja2, pytest), then first-party (craft_cli)"

requirements-completed: [HELP-01, HELP-04]

# Metrics
duration: 8min
completed: 2026-02-23
---

# Phase 2 Plan 01: Private Helpers (_extract_flags, _make_jinja_env) Summary

**_extract_flags extracts argparse optional flags as FlagInfo objects (with positional/suppressed exclusion); _make_jinja_env builds a StrictUndefined Jinja2 Environment with indent-first and repeat custom filters**

## Performance

- **Duration:** ~8 min
- **Started:** 2026-02-23T15:54:02Z
- **Completed:** 2026-02-23T16:02:00Z
- **Tasks:** 2 (Feature 1: _extract_flags RED/GREEN/REFACTOR, Feature 2: _make_jinja_env RED/GREEN/REFACTOR)
- **Files modified:** 2

## Accomplishments

- Implemented `_extract_flags(command_class)` — iterates `parser._actions` with `add_help=False`, skips positionals and suppressed flags, uses longest option string as name, formats defaults as strings
- Implemented `_make_jinja_env()` — configures `Environment(StrictUndefined, autoescape=False, trim_blocks, lstrip_blocks, keep_trailing_newline)` with custom `indent` (all-lines) and `repeat` filters
- 14 new tests added (7 for each function), all 26 tests pass with zero regressions from Phase 1

## Task Commits

Each task was committed atomically:

1. **RED phase (both features)** - `3c8b010` (test: add failing tests for _extract_flags and _make_jinja_env)
2. **GREEN + REFACTOR (both features)** - `f691537` (feat: implement _extract_flags and _make_jinja_env)

_Note: TDD RED committed first to document failing state; GREEN includes lint fixes (Rule 1 auto-fix)._

## Files Created/Modified

- `craft_cli/gendocs.py` — Added `_extract_flags` and `_make_jinja_env` private functions; added `argparse`, `jinja2`, `BaseCommand` imports
- `tests/unit/test_gendocs.py` — Added 6 helper BaseCommand subclasses and 14 tests covering all specified behaviors

## Decisions Made

- `add_help=False` on the parser ensures `--help` never appears in `_extract_flags` output without needing an `isinstance(_HelpAction)` check — simpler and sufficient
- `blank` parameter in `_indent` made keyword-only (`*, blank: bool = False`) to satisfy ruff FBT001/FBT002 rules
- `# noqa: S701` placed on the `autoescape=False,` line specifically (not on `Environment(` line) so ruff recognizes it correctly
- Private helpers not added to `__all__` — they are consumed by Phase 2 higher-level functions, not public API

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed S701 noqa placement and FBT001/FBT002 boolean arg lint errors**
- **Found during:** Feature 2 verification (ruff check)
- **Issue:** `# noqa: S701` on `Environment(` line was flagged as unused (S701 triggers on `autoescape=False,` line); `blank: bool = False` triggered FBT001/FBT002
- **Fix:** Moved `# noqa: S701` to `autoescape=False,` line; changed `blank` to keyword-only param `*, blank: bool = False`
- **Files modified:** `craft_cli/gendocs.py`
- **Verification:** `ruff check craft_cli/gendocs.py` — All checks passed
- **Committed in:** `f691537` (Task 2 commit)

**2. [Rule 1 - Bug] Fixed I001 import sorting in test file**
- **Found during:** Feature 2 verification (ruff check)
- **Issue:** Long import line from craft_cli.gendocs violated ruff's import formatting
- **Fix:** Expanded to multi-line parenthesized import block
- **Files modified:** `tests/unit/test_gendocs.py`
- **Verification:** `ruff check tests/unit/test_gendocs.py` — All checks passed
- **Committed in:** `f691537` (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (Rule 1 - lint issues discovered during ruff verification)
**Impact on plan:** Both fixes required for ruff compliance. No scope creep.

## Issues Encountered

None beyond the lint issues documented above as deviations.

## Next Phase Readiness

- `_extract_flags` and `_make_jinja_env` are ready to be consumed by `_build_template_context` in Plan 02-02
- Both functions have comprehensive test coverage
- No blockers for Plan 02-02

---
*Phase: 02-private-helpers*
*Completed: 2026-02-23*
