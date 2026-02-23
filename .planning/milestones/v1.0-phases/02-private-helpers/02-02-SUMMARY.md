---
phase: 02-private-helpers
plan: "02"
subsystem: documentation
tags: [argparse, jinja2, craft-cli, gendocs, tdd]

# Dependency graph
requires:
  - phase: 02-01
    provides: _extract_flags and _make_jinja_env private helpers used by _build_template_context
provides:
  - _infer_related: sibling command discovery with explicit/inferred/validated modes
  - _build_template_context: complete 10-key Jinja2 template context builder
affects: [03-public-api]

# Tech tracking
tech-stack:
  added: []
  patterns: [TDD RED/GREEN/REFACTOR, argparse for synopsis extraction via format_usage()]

key-files:
  created: []
  modified:
    - craft_cli/gendocs.py
    - tests/unit/test_gendocs.py

key-decisions:
  - "Use identity check (c is not command_class) not name comparison to exclude self from sibling inference"
  - "related_commands=[] returns [] immediately (no iteration needed); distinct from None inference path"
  - "synopsis extracted via argparse format_usage() with regex strip of 'usage: ' prefix"
  - "Empty command_name or help_msg raises ValueError at context-build time (not at class definition)"

patterns-established:
  - "Pattern: _infer_related uses identity check (c is not command_class) to exclude self from siblings"
  - "Pattern: _build_template_context validates inputs early, composes other helpers in sequence"

requirements-completed: [HELP-02, HELP-03]

# Metrics
duration: 2min
completed: 2026-02-23
---

# Phase 2 Plan 02: _infer_related and _build_template_context Summary

**_infer_related for sibling discovery and _build_template_context assembling the complete 10-key Jinja2 context dict, completing Phase 2's private helper layer**

## Performance

- **Duration:** 2 min
- **Started:** 2026-02-23T15:58:29Z
- **Completed:** 2026-02-23T16:00:42Z
- **Tasks:** 2 (implemented together as RED/GREEN/REFACTOR)
- **Files modified:** 2

## Accomplishments

- `_infer_related` implemented: returns explicit related_commands as-is (with validation), infers sorted non-hidden siblings when None, returns empty list for edge cases
- `_build_template_context` implemented: composes `_extract_flags`, `_infer_related`, and argparse `format_usage()` into a 10-key dict for Jinja2 templates
- 48 total tests passing — no regressions from Phase 1 or Plan 02-01

## Task Commits

Each task was committed atomically:

1. **RED phase (both features)** - `fb470d9` (test)
2. **GREEN + REFACTOR (both features + ruff fixes)** - `6308e87` (feat)

_Note: TDD tasks may have multiple commits (test -> feat -> refactor)_

## Files Created/Modified

- `craft_cli/gendocs.py` - Added `_infer_related` and `_build_template_context`, added `import re` and `CommandGroup` import
- `tests/unit/test_gendocs.py` - Added 22 new test cases (8 for `_infer_related`, 14 for `_build_template_context`), helper command classes

## Decisions Made

- Use identity check (`c is not command_class`) not name comparison to exclude self from sibling inference — safer per research pitfall noted in plan
- `related_commands = []` short-circuits immediately (returns `[]`) before any name validation — distinct from `None` inference path
- Synopsis extracted via argparse `format_usage()` with `re.sub(r"^usage:\s*", "", raw_usage).strip()` — matches argparse's output format across Python versions
- Empty `command_name` or `help_msg` validated early in `_build_template_context` with clear ValueError messages

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed ruff I001 import sort and PT011 broad pytest.raises**
- **Found during:** Task 2 GREEN phase, ruff check
- **Issue:** `CommandGroup` imported on separate line from `BaseCommand` (I001); two `pytest.raises(ValueError)` without `match` parameter (PT011)
- **Fix:** Merged dispatcher imports; added `match=` parameters to both ValueError raises
- **Files modified:** `tests/unit/test_gendocs.py`
- **Verification:** `ruff check` passes with "All checks passed!"
- **Committed in:** `6308e87` (Task 2 commit)

---

**Total deviations:** 1 auto-fixed (Rule 1 - ruff lint violations)
**Impact on plan:** Trivial style fix; no behavior change. No scope creep.

## Issues Encountered

None — plan executed smoothly. Both functions passed all tests on first GREEN attempt.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 2 private helper layer is complete: `_extract_flags`, `_make_jinja_env`, `_infer_related`, `_build_template_context` all implemented and tested
- Phase 3 (public API: `gen_docs()` and `gen_docs_tree()`) can now call `_build_template_context` and `_make_jinja_env` directly
- Research flags to resolve before Phase 3: `app_config` argument threading; synopsis positional argument format

## Self-Check: PASSED

All files found. All commits verified.

---
*Phase: 02-private-helpers*
*Completed: 2026-02-23*
