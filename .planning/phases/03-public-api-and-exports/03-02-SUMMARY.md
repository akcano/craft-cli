---
phase: 03-public-api-and-exports
plan: 02
subsystem: api
tags: [python, jinja2, pathlib, tdd, doc-generation]

# Dependency graph
requires:
  - phase: 03-01
    provides: gen_docs() single-command doc generation function
  - phase: 02-02
    provides: _build_template_context() and _infer_related() private helpers
  - phase: 02-01
    provides: _extract_flags(), _make_jinja_env(), _indent(), _repeat() private helpers
provides:
  - gen_docs_tree() public function for full documentation tree generation
  - Creates one file per non-hidden command plus index file in output_dir
  - Configurable file_prepender callback applied to all written files
  - Configurable file_extension (default .md)
  - Returns list[str] of command filenames (index excluded)
affects: [03-03-public-api-and-exports]

# Tech tracking
tech-stack:
  added: [pathlib (stdlib), collections.abc.Callable]
  patterns: [compile Jinja2 templates once before loop, pathlib.Path.mkdir for directory creation]

key-files:
  created: []
  modified:
    - craft_cli/gendocs.py
    - tests/unit/test_gendocs.py

key-decisions:
  - "gen_docs_tree compiles templates ONCE before the loop (not per command call)"
  - "file_prepender applied to both command files AND index file"
  - "Return value is command filenames ONLY (index file excluded)"
  - "Use pathlib.Path.mkdir(parents=True, exist_ok=True) not os.makedirs (ruff PTH rules)"
  - "output_dir typed as pathlib.Path, normalize with pathlib.Path(output_dir) at top for str|Path flexibility"
  - "files_context entries contain filename, command_name, short, group_name for index template"
  - "Hidden commands excluded from both output files and files_context (not in index)"

patterns-established:
  - "TDD RED/GREEN: write failing tests first, then minimal implementation to pass"
  - "Template compilation outside inner loop for performance"
  - "Explicit encoding='utf-8' on all file writes"

requirements-completed: [API-02, API-03, API-04, API-05, TEST-01]

# Metrics
duration: 1min
completed: 2026-02-23
---

# Phase 3 Plan 02: gen_docs_tree() Summary

**gen_docs_tree() public function that writes one file per non-hidden command plus an index file to output_dir, with configurable file_prepender and file_extension, returning command filenames only**

## Performance

- **Duration:** 1 min
- **Started:** 2026-02-23T17:34:47Z
- **Completed:** 2026-02-23T17:36:07Z
- **Tasks:** 2 (RED + GREEN)
- **Files modified:** 2

## Accomplishments
- Added 10 failing tests for gen_docs_tree() covering all specified behaviors (TDD RED)
- Implemented gen_docs_tree() in craft_cli/gendocs.py with full test coverage (TDD GREEN)
- All 64 tests pass (10 new + 54 prior), ruff check clean
- Hidden command exclusion, file_prepender on all files, hyphenated filenames, directory creation all verified

## Task Commits

Each task was committed atomically:

1. **Task 1: RED — Write failing tests for gen_docs_tree()** - `42a7ab7` (test)
2. **Task 2: GREEN — Implement gen_docs_tree() function** - `a7896ab` (feat)

_Note: TDD tasks have separate test and feat commits_

## Files Created/Modified
- `craft_cli/gendocs.py` - Added gen_docs_tree() function, pathlib and Callable imports
- `tests/unit/test_gendocs.py` - Added gen_docs_tree import, _RemoteAddCommand helper, 10 test functions

## Decisions Made
- Compile Jinja2 templates once before the loop rather than per command for efficiency
- file_prepender applied to all written files (command files AND index file) per CONTEXT.md spec
- files_context dict entries include filename, command_name, short, group_name for rich index templates
- output_dir accepts str or Path (normalized with pathlib.Path() at function entry)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- gen_docs_tree() complete and tested, ready for 03-03 (__all__ exports update)
- No blockers

---
*Phase: 03-public-api-and-exports*
*Completed: 2026-02-23*
